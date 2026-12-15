# FinLens Step 36E.1 — Shadow query understanding experiment

This adds a separate experiment, not a production router. It reuses the already observed Step 36D dataset and compares (1) the original strict financial path, (2) deterministic explicit-field normalization, and (3) the original fast path plus Qwen fallback with exact field agreement against independent lexical anchors. No answer is generated and no retrieval query is run. Existing scripts, thresholds and results are unchanged. The model sees only the question and a fixed schema prompt, never reference answers or source chunks.

## Run from the FinLens project in the existing virtual environment

```bash
python -m pytest tests/ -q
python src/experiment_query_understanding.py --local-use-confirmed
open data/processed/extraction/mvp_evidence_approval_v1/query_understanding_experiment_v1/
```

Expected regression total: 540 tests if previous total was 530. No model download is needed; the cached Qwen revision and weight hashes are checked against the original Step 36C run. Existing challenge hashes and source lineage are checked; existing result directories are not overwritten. Python-level network guard and offline model loading are enabled. These are not an OS-level sandbox.

17 cases: 10 answerable financial, 2 financial unavailable (valid retrieval plans, not answers), 3 restricted (no model call), 2 clarification (no invented plan). 13 narrative cases are deferred. The model fallback is expected to be called on six failed financial paraphrases and two incomplete clarification controls. The original strict successful path is retained. The model must agree with the explicit-field anchors, so this measures model instruction following and whether model fallback matches the deterministic alternative, not a general-purpose semantic parser. These guards are deliberately narrow and cannot establish broad safety; no serving permissions change.

Output `case_results.json` includes original questions, raw model proposals, normalized fields and per-method scores; `model_metadata.json` records model and prompt; `summary.json` records aggregate plan-level metrics. Share summary and optionally case results for diagnostics. Never overwrite prior runs. This is a regression experiment on seen questions, not a fresh holdout. Narrative answerability, end-to-end accuracy, and production validation remain pending.
