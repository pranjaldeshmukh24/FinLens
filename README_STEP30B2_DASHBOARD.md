# Step 30B.2.1 — Local pilot review dashboard
Extract into FinLens root, after Step 30B.2. The CLI results are a functional test only, not a valid source review. The dashboard never reads or overwrites that run. It uses the original pilot packet and rechecks the proposal/source hashes. All approvals remain false.

Install free dependencies (requires internet for package installation only):

```sh
python -m pip install 'streamlit>=1.40,<2' 'PyMuPDF>=1.24,<2' 'openpyxl>=3.1,<4'
python -m pytest tests/ -q
python -m streamlit run src/pilot_review_dashboard.py --server.address 127.0.0.1 --browser.gatherUsageStats false -- --local-use-confirmed
```

Open the local address printed in the terminal. Compare the original PDF page or workbook cells to the evidence on the right. PDF page numbers are physical 1-based. Excel displays cached values; if missing, do not infer. Pass requires explicit confirmation. Hold requires a reason. Skip if unable to verify. Submit once per record. Refresh or restart to resume. Do not select Pass merely to advance. No batch approvals. Saved decisions cannot be edited in this version: if one is accidental, stop and flag it before any approval step.

Review results are saved atomically to `data/processed/extraction/mvp_evidence_approval_v1/dashboard_review_v1/review_state.json` and `summary.json`. The state is authoritative if interrupted between writes; completing the review regenerates the summary. Only share summary.json (no raw passages or values). All previous files remain unchanged. Future approval code must use only this dashboard review and explicitly exclude the CLI test; a completed pilot does not approve any unreviewed candidates or establish independent verification. No external API or cloud storage is used. Keep the app bound to localhost and disable usage statistics as shown.
