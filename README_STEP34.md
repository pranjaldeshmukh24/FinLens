# Step 34 — Draft golden evaluation dataset

Install in the FinLens root, then run `python -m pytest tests/ -q` (442 expected if the previous baseline was 430).

Run `python src/build_golden_eval_dataset.py --local-use-confirmed` from the root. No dependency or model download is needed. It validates the approved chunks, embeddings, model metadata, and exact Step 33 database hash through the prior implementation. It reads the database in read-only mode; it does not execute queries against the retrieval functions or generate answers. It does not modify approvals. It refuses to overwrite an existing output directory.

Outputs under `data/processed/extraction/mvp_evidence_approval_v1/golden_eval_v1/`:
- `eval_cases.json`: 50 authored draft cases, expected outcomes, reference answers, source IDs/locators and explicit retrieval arguments where applicable.
- `review_labels.md`: readable label review. Verify source claims and unanswerable labels against the authorized pilot. Do not treat absence from the pilot as absence from the world. Review status remains pending; do not edit the generated JSON in place. Record corrections separately.
- `summary.json`: counts and lineage hashes.

30 development cases (HDFC Bank, Maruti, TCS) and 20 holdout cases (HUL, Reliance). No shared company or positive evidence IDs across splits. Holdout is frozen but not blinded; it is not an independent test corpus. Do not tune on holdout. The labels derive from the previously reviewed pilot and require owner review; these are not independently validated gold labels. Two narrative questions per passage are correlated. Five same-company/year unrelated questions intentionally test the distinction between candidate retrieval and answerability. Policy and clarification cases are future end-to-end checks, not tests of the current retrieval CLI. Explicit arguments are oracle routing labels, not evidence that natural-language routing works. No similarity threshold or retrieval accuracy is estimated here.

Send summary.json and regression output. Keep case data and references local. Before scoring, review the labels and flag corrections; the next step can freeze the reviewed dataset and implement the harness.
