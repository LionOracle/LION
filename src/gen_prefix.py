import csv
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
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
ASSERT_PAT = re.compile(
    r"^\s*(?:org\.junit\.Assert\.)?(?:assert\w+|fail)\s*\(.*\)\s*;\s*$",
    re.MULTILINE,
)


def strip_to_prefix(java_method, idx):
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", java_method, flags=re.DOTALL)
    code = re.sub(r"@Test\s*\([^)]*\)", "@Test", code)
    code = ASSERT_PAT.sub("", code)
    code = re.sub(r"public\s+void\s+\w+\s*\(", f"public void test{idx}(", code, count=1)
    lines = [ln for ln in code.splitlines() if ln.strip()]
    return "\n".join(lines)


def generate_prefixes(work_dir, mode="patch_free"):
    tpl_name = "gen_prefix_patch_free.txt" if mode == "patch_free" else "gen_prefix_patch_informed.txt"
    with open(os.path.join(SCRIPT_DIR, "template", tpl_name), "r", encoding="utf-8") as f:
        template = f.read()

    df = pd.read_csv(f"{work_dir}/focal_inputs.csv")
    out_file = f"{work_dir}/generated_prefixes_{mode}.csv"
    lock = threading.Lock()
    with open(out_file, "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(["focal_index", "test_index", "whole_test", "stripped_prefix"])

    def run_row(i, row):
        params = {
            "focal_method": row["focal_method"],
            "javadoc": "" if pd.isna(row.get("docstring")) else row["docstring"],
            "context": "" if pd.isna(row.get("context")) else row["context"],
        }
        if mode == "patch_informed":
            params["patch"] = row["patch"]
        reply = query_llm.invoke_template(template, **params)
        blocks = re.findall(r"```java(.*?)```", reply, re.DOTALL)
        with lock, open(out_file, "a", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            for j, blk in enumerate(blocks, 1):
                whole = blk.strip()
                writer.writerow([i, j, whole, strip_to_prefix(whole, j)])

    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = [ex.submit(run_row, i, df.loc[i]) for i in df.index]
        for _ in as_completed(futures):
            pass


if __name__ == "__main__":
    work_dir = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "patch_free"
    if mode not in ("patch_free", "patch_informed"):
        raise SystemExit("Usage: python gen_prefix.py <work_dir> [patch_free|patch_informed]")
    generate_prefixes(work_dir, mode)
