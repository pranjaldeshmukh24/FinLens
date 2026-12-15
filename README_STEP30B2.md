# Step 30B.2 — Pilot source review
Requires Step 30B.1 and its generated output. Extract into the FinLens root.
Run `python -m pytest tests/ -q`, then `python src/review_pilot_evidence.py --local-use-confirmed` if local processing is permitted.
Open each original source locally and compare with the displayed candidate. Enter p only after an exact source match, h if there is a discrepancy, or s if you cannot verify. A hold requires a reason. No decision enables retrieval. This is self-review, not independent review. The pilot is purposive and does not establish accuracy of the remaining 236 eligible records.
Results are written under data/processed/extraction/mvp_evidence_approval_v1/pilot_decisions_v1/. Share summary.json only. Keep decisions.json and source materials local. No files are changed in the proposal. Existing output is not overwritten. If interrupted before completion, decisions are not saved and the review can be restarted.
