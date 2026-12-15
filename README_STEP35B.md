# Step 35B — Freeze pilot evaluation configuration

Before running the freeze, personally review `data/processed/extraction/mvp_evidence_approval_v1/golden_eval_v1/review_labels.md` against the authorized pilot. Check all 50 expected outcomes, the 20 answerable references and source citations. Check the original HUL workbook quarter/unit/basis headers and C49/E49; verify HDFC-05's second investment-operations claim. If a substantive correction is needed, stop and version the dataset and development evaluation; do not modify an existing run. HINDUNILVR-07's wording typo is retained deliberately to preserve the original benchmark. No tuning on holdout.

Only if all 50 unchanged labels are acceptable for this limited pilot, run:

```bash
python -m pytest tests/ -q
python src/freeze_eval_config.py --local-use-confirmed --owner-reviewed-all-50-labels
open data/processed/extraction/mvp_evidence_approval_v1/offline_eval_frozen_v1/
```

The second flag is an owner attestation, not independent gold verification. The script rechecks source and database lineage via the existing loaders, checks the exact stored development result and calibration hashes, reproduces the threshold from stored development scores, checks the review document against the dataset, and checks HDFC-05's second phrase. It writes `frozen_config.json` and `summary.json` in a new directory; original artifacts are preserved. No holdout queries or model inference are executed. This package is pinned to the user's reported Step 35A run, not a generic freeze tool. Threshold: 0.5669185113849664, top-k 3. No new retrieval permissions, no cloud or network, no production validation. Source verification still relies on local original files and the existing pilot approval. Share the summary, not raw records. 8 new tests (expected project baseline 462).
