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
with open(os.path.join(SCRIPT_DIR, "template", "gen_intent.txt"), "r", encoding="utf-8") as f:
    TEMPLATE_INTENT = f.read()


def extract_method_signature(method_code):
    if pd.isna(method_code):
        return ""
    cleaned = re.sub(r"/\*.*?\*/|//[^\n]*", "", str(method_code), flags=re.DOTALL).strip()
    match = re.search(r"^[\s\S]*?\)\s*(?:throws\s+[\w.$]+(?:\s*,\s*[\w.$]+)*)?\s*[{;]", cleaned)
    return match.group(0)[:-1].strip() if match else cleaned


def get_block_text(content, index):
    match = re.search(r"```(?:plaintext|text)?\s*(.*?)```", content, re.DOTALL)
    if match:
        return match.group(1).strip()
    print(f"row {index} no plaintext block")
    return " "


def process_intent(base_path, intents_name="intents", test_inputs_name="test_inputs"):
    df_a = pd.read_csv(f"{base_path}/{intents_name}.csv")
    df_b = pd.read_csv(f"{base_path}/inputs.csv")
    for _, row in df_a.iterrows():
        idx = int(row["index"])
        text = get_block_text(str(row["intent"]), idx)
        if pd.notna(text) and idx < len(df_b):
            df_b.loc[idx, "test_intent"] = text
            df_b.loc[idx, "test_scenario"] = text
    df_b.to_csv(f"{base_path}/{test_inputs_name}.csv", index=False)


def get_intent(inputs_path, context_path, output_file, case_list, signature_only=False):
    df = pd.read_csv(inputs_path)
    df_context = pd.read_csv(context_path)
    df_context.index = df_context.index.astype(int)
    df.index = df.index.astype(int)
    df["context"] = df_context["context"]

    write_lock = threading.Lock()
    if not os.path.exists(output_file):
        with open(output_file, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(["index", "intent"])

    def process_row(index, row):
        focal = extract_method_signature(row["focal_method"]) if signature_only else row["focal_method"]
        try:
            answer = query_llm.get_intent_from_test_prefix(
                TEMPLATE_INTENT,
                row["test_prefix_true"],
                focal,
                row["context"],
                row["docstring"],
            )
            with write_lock:
                with open(output_file, "a", encoding="utf-8", newline="") as f:
                    csv.writer(f).writerow([index, answer])
        except Exception as e:
            print(f"row {index} error: {e}")

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(process_row, i, df.loc[i]) for i in set(case_list) if i in df.index]
        for _ in as_completed(futures):
            pass


if __name__ == "__main__":
    base_path = sys.argv[1]
    sig_only = "--signature-only" in sys.argv[2:]
    inputs_path = f"{base_path}/inputs.csv"
    context_path = f"{base_path}/context.csv"
    intent_path = f"{base_path}/intents.csv"
    df = pd.read_csv(inputs_path)
    get_intent(inputs_path, context_path, intent_path, list(range(len(df))), signature_only=sig_only)
    process_intent(base_path)
