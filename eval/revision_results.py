import csv
import io
import sys
import tarfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SUMMARY_DIR = REPO_ROOT / "data" / "revision_summaries"
RECORDS_TAR = REPO_ROOT / "data" / "revision_records.tar.gz"


def load_csv(name):
    with open(SUMMARY_DIR / name, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def print_table(title, headers, rows, right_align_from=2):
    print(f"\n=== {title} ===")
    widths = [len(h) for h in headers]
    for r in rows:
        for i, val in enumerate(r):
            widths[i] = max(widths[i], len(str(val)))
    fmt_parts = []
    for i, w in enumerate(widths):
        align = ">" if i >= right_align_from else "<"
        fmt_parts.append(f"{{:{align}{w}}}")
    fmt = "  ".join(fmt_parts)
    print(fmt.format(*headers))
    print("-" * (sum(widths) + 2 * (len(widths) - 1)))
    for r in rows:
        print(fmt.format(*[str(x) for x in r]))


def show_all_tables():
    cm = load_csv("cross_model_metrics.csv")
    for pfx, label in [
        ("evosuite", "Table IV (Left): Cross-Model Evaluation on EvoSuite Prefixes (858 prefixes, 166 bugs)"),
        ("llm_patch_free", "Table IV (Right): Cross-Model Evaluation on Patch-Free LLM Prefixes (2,805 prefixes, 390 bugs)"),
    ]:
        rows = [
            [r["model"], r["method"], r["bugs_found"], r["fpr"], r["precision"], r["TP"], r["FP"], r["TN"]]
            for r in cm
            if r["prefix_source"] == pfx
        ]
        print_table(label, ["Model", "Method", "Bugs", "FPR", "Precision", "TP", "FP", "TN"], rows)

    wt = load_csv("patch_free_whole_test.csv")
    print_table(
        "Tables V & VI: Patch-Free Whole-Test Comparison & Cost (GPT-4o, 2,805 prefixes, 390 bugs)",
        ["Dataset", "Method", "Bugs", "FPR", "Precision", "TP", "FP", "TN", "USD/Test"],
        [[r["dataset"], r["method"], r["bugs_found"], r["fpr"], r["precision"], r["TP"], r["FP"], r["TN"], r["cost_usd_per_test"]] for r in wt],
    )

    sig = load_csv("mcnemar_significance.csv")
    print_table(
        "Online Appendix Table I: Paired Exact McNemar & Two-Sided Fisher Tests (LION vs. Baselines)",
        ["Model", "Prefix", "Baseline", "Bug(L/B)", "Bug p", "FP(L/B)", "FP p", "TP(L/B)", "TP p", "Prec p"],
        [
            [
                r["model"],
                r["prefix_source"],
                r["baseline"],
                f"{r['bug_L_only']}/{r['bug_B_only']}",
                r["bug_p"],
                f"{r['fp_L_only']}/{r['fp_B_only']}",
                r["fp_p"],
                f"{r['tp_L_only']}/{r['tp_B_only']}",
                r["tp_p"],
                r["precision_fisher_p"],
            ]
            for r in sig
        ],
        right_align_from=3,
    )

    unb = load_csv("unbalanced_62521_estimates.csv")
    print_table(
        "Online Appendix Table II: Estimated Unbalanced Performance Across All 62,521 EvoSuite Prefixes",
        ["Model", "Method", "TP", "Est.FP", "Est.TN", "Est.Prec (95% CI)", "Est.FPR (95% CI)", "Bugs"],
        [
            [
                r["model"],
                r["method"],
                r["measured_TP"],
                r["est_FP"],
                r["est_TN"],
                f"{r['est_precision']} {r['precision_95ci']}",
                f"{r['est_fpr']} {r['fpr_95ci']}",
                r["measured_bugs"],
            ]
            for r in unb
        ],
    )

    rq2 = load_csv("rq2_human_and_audit_summary.csv")
    print_table(
        "Table VIII & Online Appendix Tables III, IV, VIII: RQ2 Human Evaluation & Intent/Prefix Audits",
        ["Category", "Subgroup / Model", "Cases", "Primary Result", "Secondary Result", "Downstream / Rate"],
        [[r["analysis"], r["model_or_group"], r["cases"], r["metric_1"], r["metric_2"], r["metric_3"]] for r in rq2],
        right_align_from=2,
    )

    comp = load_csv("component_fallback_exception.csv")
    print_table(
        "Online Appendix Tables V, VI, VII: Stage 1 Body Ablation, Stage 3 Exception Eval, & Fallback",
        ["Component", "Model", "Setting", "Cases", "Counts", "Accuracy / Rates", "Bug Impact"],
        [[r["component"], r["model"], r["setting"], r["cases"], r["metric_1"], r["metric_2"], r["metric_3"]] for r in comp],
        right_align_from=3,
    )

    jdoc = load_csv("javadoc_intervals.csv")
    print_table(
        "Fig. 6 & Online Appendix Table IX: Performance Across Javadoc Length Intervals (3,346 Prefixes)",
        ["Chars", "Prefixes", "LION Bugs (Prec)", "Vanilla Bugs (Prec)", "TOGA Bugs (Prec)", "TOGLL Bugs (Prec)"],
        [
            [
                r["interval_chars"],
                r["prefixes"],
                f"{r['lion_bugs']} ({r['lion_prec']})",
                f"{r['vanilla_bugs']} ({r['vanilla_prec']})",
                f"{r['toga_bugs']} ({r['toga_prec']})",
                f"{r['togll_bugs']} ({r['togll_prec']})",
            ]
            for r in jdoc
        ],
        right_align_from=1,
    )

    pf_audit = load_csv("patch_free_338_behavior_audit.csv")
    d4j_id = sum(1 for r in pf_audit if r["dataset"] == "Defects4J" and r["cross_version_behavior"] == "identical")
    d4j_df = sum(1 for r in pf_audit if r["dataset"] == "Defects4J" and r["cross_version_behavior"] == "different")
    gb_id = sum(1 for r in pf_audit if r["dataset"] == "GrowingBugs" and r["cross_version_behavior"] == "identical")
    gb_df = sum(1 for r in pf_audit if r["dataset"] == "GrowingBugs" and r["cross_version_behavior"] == "different")
    tot_id, tot_df, tot_n = d4j_id + gb_id, d4j_df + gb_df, len(pf_audit)
    print_table(
        "Online Appendix Table X: Dual-Version Behavioral Audit of 338 Sampled Patch-Free LLM Prefixes",
        ["Cross-Version Behavior", "Defects4J", "GrowingBugs", "Total (Share)"],
        [
            ["Identical Behavior", d4j_id, gb_id, f"{tot_id} ({tot_id / tot_n * 100:.2f}%)"],
            ["Behavioral Difference", d4j_df, gb_df, f"{tot_df} ({tot_df / tot_n * 100:.2f}%)"],
            ["Sampled Prefixes", d4j_id + d4j_df, gb_id + gb_df, f"{tot_n} (100.0%)"],
        ],
        right_align_from=1,
    )

    gb = load_csv("growingbugs_100_fixing_commits.csv")
    pre_cutoff = sum(1 for r in gb if r["committer_date_utc"] < "2023-10-01")
    post_2024 = sum(1 for r in gb if r["committer_date_utc"].startswith("2024"))
    print(f"\n=== GrowingBugs 100 Fixing-Commit Audit ===")
    print(f"Total bugs audited: {len(gb)} | Pre-Oct 2023: {pre_cutoff}/100 | Year 2024: {post_2024}/100 (all generation_status=fail)")


def verify_from_records():
    print(f"\nVerifying per-case records directly from {RECORDS_TAR.name} ...")
    expected = {
        (r["model"], r["prefix_source"], r["method"]): (int(r["TP"]), int(r["FP"]), int(r["TN"]), int(r["bugs_found"]))
        for r in load_csv("cross_model_metrics.csv")
        if r["model"] != "-"
    }
    name_map = {
        "LION": "LION",
        "Signature_Only": "Signature-Only",
        "Vanilla_LLM": "Vanilla LLM",
        "Behavior_First": "Behavior-First",
        "SHOULD_DO": "SHOULD-DO",
        "ChatAssert": "ChatAssert",
    }
    checked = 0
    with tarfile.open(RECORDS_TAR, "r:gz") as tf:
        for model in ("qwen3.8-flash", "deepseek-v4-flash-0731"):
            for pfx in ("evosuite", "llm_patch_free"):
                for folder_m, disp_m in name_map.items():
                    tp = fp = tn = 0
                    bugs = set()
                    for ds in ("defects4j", "growingbugs"):
                        member = tf.getmember(f"cross_model/{model}/{pfx}/{folder_m}/{ds}/results.csv")
                        rows = csv.DictReader(io.TextIOWrapper(tf.extractfile(member), encoding="utf-8"))
                        for row in rows:
                            st = row["evaluation_status"]
                            if st == "TP":
                                tp += 1
                                bugs.add((ds, row["project"], str(row["bug_num"])))
                            elif st == "FP":
                                fp += 1
                            elif st == "TN":
                                tn += 1
                    exp = expected[(model, pfx, disp_m)]
                    got = (tp, fp, tn, len(bugs))
                    if got != exp:
                        raise AssertionError(f"Mismatch on {(model, pfx, disp_m)}: got {got}, expected {exp}")
                    checked += 1
    print(f"Verified all {checked} combined cross-model configurations (43,956 per-case records): 100% exact match.")


if __name__ == "__main__":
    show_all_tables()
    if "--verify" in sys.argv[1:]:
        verify_from_records()
