# LION: Replication Package and Online Appendix

Replication artifact and online appendix for **"LLM-Based Test Oracle Generation Augmented by Automated Test Intent Inference"**.

- **Online Appendix Webpage (GitHub Pages / Static HTML):** [`docs/index.html`](docs/index.html) [Online Pages](https://lionoracle.github.io/LION/)
- **Online Appendix PDF:** [`docs/Online_Appendix.pdf`](docs/Online_Appendix.pdf)

---

## Quick Display of All Experimental Results

You can inspect all cross-model, patch-free, unbalanced, human-study, ablation, and statistical significance tables in one command (and optionally verify all 43,956 per-case evaluation records directly from `data/revision_records.tar.gz`):

```bash
python eval/revision_results.py --verify
```

To print the original GPT-4o RQ1 and RQ3 ablation tables from `data/run_record.tar.gz` and `RQ3/ablation_run_record.tar.gz`:

```bash
tar -xzvf data/run_record.tar.gz -C data
tar -xzvf RQ3/ablation_run_record.tar.gz -C RQ3
cd eval
python rq1.py
python rq3.py
```

---

## Artifact Map to Manuscript & Online Appendix

| Paper / Online Appendix Section | Files in This Repository |
| :--- | :--- |
| **Online Appendix (Appendices A–D, Tables I–X)** | [`docs/index.html`](docs/index.html), [`docs/Online_Appendix.pdf`](docs/Online_Appendix.pdf) |
| **Prompt Templates (LION, 4 Controlled Baselines, Prefix Gen)** | [`src/template/`](src/template/) (`gen_intent.txt`, `gen_oracle.txt`, `vote_oracle.txt`, `exception_judge.txt`, `signature_only.txt`, `baseline_llm.txt`, `behavior_first.txt`, `should_do.txt`, `gen_prefix_patch_free.txt`, `gen_prefix_patch_informed.txt`) |
| **Tables I–III & VII (GPT-4o RQ1 & RQ3 Ablations)** | `data/run_record.tar.gz`, `RQ3/ablation_run_record.tar.gz`, `eval/rq1.py`, `eval/rq3.py` |
| **Table IV (Cross-Model Evaluation: Qwen3.8-flash & DeepSeek-V4-flash)** | `data/revision_summaries/cross_model_metrics.csv`, `data/revision_records.tar.gz` (`cross_model/`), `eval/revision_results.py` |
| **Tables V & VI (Patch-Free Whole-Test & Cost Comparison)** | `data/revision_summaries/patch_free_whole_test.csv`, `data/revision_records.tar.gz` (`patch_free_baselines/`) |
| **Table VIII & RQ2 Intent / Prefix Validity Summaries** | `RQ2/`, `data/revision_summaries/rq2_human_and_audit_summary.csv` |
| **Online Appendix Table I (Paired McNemar & Fisher Tests)** | `data/revision_summaries/mcnemar_significance.csv` |
| **Online Appendix Table II (Unbalanced 62,521 EvoSuite Estimates)** | `data/revision_summaries/unbalanced_62521_estimates.csv` |
| **Online Appendix Tables V–VII & IX (Stage 1 Body, Stage 3, Fallback, Fig. 6)** | `data/revision_summaries/component_fallback_exception.csv`, `data/revision_summaries/javadoc_intervals.csv`, `data/revision_records.tar.gz` (`stage1_ablation/`) |
| **Online Appendix Table X (338-Prefix Patch-Free Behavioral Audit)** | `data/revision_summaries/patch_free_338_behavior_audit.csv` |
| **GrowingBugs 100 Fixing-Commit Dates (UTC)** | `data/revision_summaries/growingbugs_100_fixing_commits.csv` |

---

## Environment Preparation

```bash
conda create -n LION python=3.9
pip install -r requirements.txt
```

- **Defects4J (v2.0.0):** https://github.com/rjust/defects4j
- **GrowingBugs (v7.0, commit `a880ccb`):** https://github.com/liuhuigmail/GrowingBugRepository

## Directory Structure

```text
.
├── data
│   ├── run_record.tar.gz                # GPT-4o RQ1 per-case records (Tables I-III)
│   ├── revision_records.tar.gz          # Cross-model, patch-free TOGA/TOGLL, and Stage 1 ablation records
│   └── revision_summaries/              # Clean summary CSVs for Tables IV-VIII & Online Appendix Tables I-X
├── docs
│   ├── index.html                       # Static Online Appendix webpage (ready for GitHub Pages)
│   ├── style.css
│   └── Online_Appendix.pdf              # Standalone Online Appendix PDF
├── eval
│   ├── revision_results.py              # One-click table display and 43,956-record verifier
│   ├── rq1.py                           # Display script for GPT-4o RQ1 tables
│   └── rq3.py                           # Display script for GPT-4o RQ3 ablation tables
├── RQ1                                  # Defects4J / GrowingBugs test execution harness & TOGA runner
├── RQ2                                  # 350 sampled RQ2 inputs, 3-rater scores, and ICC notebook
├── RQ3
│   └── ablation_run_record.tar.gz       # GPT-4o RQ3 ablation records (Table VII)
├── src
│   ├── get_intent.py                    # LION Stage 1: Test Intent Inference (--signature-only supported)
│   ├── gen_oracle.py                    # LION Stage 2: Assertion Generation (3 candidates, body hidden)
│   ├── voter.py                         # LION Algorithm 1: Pairwise semantic-equivalence voting
│   ├── exception_judge.py               # LION Stage 3: Exception Inference
│   ├── baseline_llm.py                  # Controlled 3-sample baselines (vanilla / signature_only / behavior_first / should_do)
│   ├── gen_prefix.py                    # LLM prefix generator (patch_free / patch_informed)
│   ├── ablation.py                      # RQ3 component ablation runner
│   ├── postprocess.py
│   ├── processing.py
│   └── template/                        # Prompt templates (.txt)
├── requirements.txt
└── README.md
```

---

## Core Execution Steps

Configure `OPENAI_API_KEY`, `OPENAI_API_BASE`, and optional `LLM_MODEL` (defaults to `gpt-4o-2024-11-20`; set to `qwen3.8-flash` or `deepseek-v4-flash-0731` for cross-model runs) in `src/.env`.

Each `work_dir` contains `inputs.csv` (focal method, Javadoc, and stripped executable prefix), `meta.csv` (project, bug ID, and test name), and `context.csv` (enclosing class declarations).

### 1. Run LION

```bash
cd src
python get_intent.py <work_dir>
python gen_oracle.py <work_dir>
python voter.py <work_dir>
python exception_judge.py <work_dir>
```

For the controlled Stage 1 focal-body ablation (providing only the focal method signature in Stage 1):

```bash
python get_intent.py <work_dir> --signature-only
```

### 2. Run Controlled Three-Sample Plain-LLM Baselines

All four controlled baselines generate three independent samples and aggregate them with the same pairwise semantic-equivalence voter (`voter.py`, Algorithm 1):

```bash
cd src
python baseline_llm.py <work_dir> vanilla          # or: signature_only | behavior_first | should_do
python voter.py <work_dir>
```

### 3. Generate LLM Test Prefixes

```bash
cd src
python gen_prefix.py <work_dir> patch_free         # or: patch_informed
```

### 4. Execute Generated Test Suites on Defects4J / GrowingBugs

```bash
tar -xzvf data/run_record.tar.gz -C data
tar -xzvf RQ1/data/test_framework.tar.gz -C RQ1/data
cd RQ1
bash run_rq1_2.sh 4 1
```
