# FinLens — Step 30B.1: Local approval review preparation

Copy the new src and tests files into the matching directories of FinLens. Do not replace existing modules or data. Keep the ZIP backup. From the project root with the venv active:

```bash
python -m pytest tests/test_prepare_local_approval_review.py -q
python -m pytest tests/ -q
python src/prepare_local_approval_review.py --local-use-confirmed
```

Only pass the flag if applicable permissions permit local processing. The flag is not an approval of evidence accuracy.

Reads Step 30A's summary, review queue, eligible and held candidate files. The review queue is pinned to the exact canonical digest of the user-uploaded snapshot. All 75 original file hashes must match; eligible and held IDs must match their respective queue subsets. Recognizes flat lists and a single unambiguous top-level wrapper containing evidence records with `evidence_id`. Unknown schemas stop rather than guessing.

Creates `data/processed/extraction/mvp_evidence_approval_v1/` with `summary.json`, `schema_profile.json` (field names and types, no values), and `pilot_review_packet.json` (local only; first eligible record per company and evidence type). The pilot is a convenience sample, not a representative audit. No evidence is approved, no original files are changed, and no external network calls are made. The script refuses to overwrite an existing output directory. Review actual numeric values, context, units, dates and narrative passages against the original documents before any approval. The candidate schema and actual PDF files were unavailable during package development; successful integration must be checked locally. Do not upload pilot packet or original data. Share only summary and schema profile if appropriate.
