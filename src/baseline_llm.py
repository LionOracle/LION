import csv
import os
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
from dotenv import load_dotenv
from processing import QueryLLM

load_dotenv()
query_llm = QueryLLM(
    model=os.getenv("LLM_MODEL", "gpt-4o-2024-11-20"),
    api_key=os.getenv("OPENAI_API_KEY"),
    api_base=os.getenv("OPENAI_API_BASE"),
)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = {
    "vanilla": "baseline_llm.txt",
    "signature_only": "signature_only.txt",
    "behavior_first": "behavior_first.txt",
    "should_do": "should_do.txt",
}


def extract_method_signature(method_code):
    if pd.isna(method_code):
        return ""
    cleaned = re.sub(r"/\*.*?\*/|//[^\n]*", "", str(method_code), flags=re.DOTALL).strip()
    match = re.search(r"^[\s\S]*?\)\s*(?:throws\s+[\w.$]+(?:\s*,\s*[\w.$]+)*)?\s*[{;]", cleaned)
    return match.group(0)[:-1].strip() if match else cleaned


def get_java_text(content, index):
    matches = re.findall(r"```java(.*?)```", content, re.DOTALL)
    if matches:
        return matches[-1].strip()
    print(f"row {index} no java block")
    return " "


def process_oracle(base_path, version):
    df_a = pd.read_csv(f"{base_path}/test_case_llm_v{version}.csv")
    df_b = pd.read_csv(f"{base_path}/meta.csv")
    for _, row in df_a.iterrows():
        idx = int(row["index"])
        code = get_java_text(str(row["test_case_llm"]), idx)
        if pd.notna(code) and idx < len(df_b):
            df_b.loc[idx, "test_case_llm"] = code
    os.makedirs(f"{base_path}/vote_tmp", exist_ok=True)
    df_b.to_csv(
        f"{base_path}/vote_tmp/oracle_v{version}.csv",
        columns=["project", "bug_num", "test_name", "test_case_llm"],
        index=False,
    )


def run_variant(inputs_path, context_path, output_file, row_list, variant):
    template_path = os.path.join(SCRIPT_DIR, "template", TEMPLATES[variant])
    with open(template_path, "r", encoding="utf-8") as f:
        template = f.read()

    df = pd.read_csv(inputs_path)
    df_context = pd.read_csv(context_path)
    df_context.index = df_context.index.astype(int)
    df.index = df.index.astype(int)
    df["context"] = df_context["context"]

    write_lock = threading.Lock()
    if os.path.exists(output_file):
        os.remove(output_file)
    with open(output_file, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(["index", "test_case_llm"])

    def process_row(index, row):
        params = {
            "test_prefix": row["test_prefix_true"],
            "javadoc": "" if pd.isna(row["docstring"]) else row["docstring"],
            "context": "" if pd.isna(row["context"]) else row["context"],
        }
        if variant == "signature_only":
            params["method_signature"] = extract_method_signature(row["focal_method"])
        else:
            params["focal_method"] = row["focal_method"]
        try:
            answer = query_llm.invoke_template(template, **params)
            with write_lock:
                with open(output_file, "a", encoding="utf-8", newline="") as f:
                    csv.writer(f).writerow([index, answer])
        except Exception as e:
            print(f"row {index} error: {e}")

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(process_row, i, df.loc[i]) for i in set(row_list) if i in df.index]
        for _ in as_completed(futures):
            pass


if __name__ == "__main__":
    base_path = sys.argv[1]
    variant = sys.argv[2] if len(sys.argv) > 2 else "vanilla"
    if variant not in TEMPLATES:
        raise SystemExit(f"Unsupported variant: {variant}. Choose from {list(TEMPLATES)}")
    inputs_path = f"{base_path}/inputs.csv"
    context_path = f"{base_path}/context.csv"
    df = pd.read_csv(inputs_path)
    rows = list(range(len(df)))
    for i in range(1, 4):
        print(f"[{variant}] sample {i}/3")
        run_variant(inputs_path, context_path, f"{base_path}/test_case_llm_v{i}.csv", rows, variant)
        process_oracle(base_path, version=i)
