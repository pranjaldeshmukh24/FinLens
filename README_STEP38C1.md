# FinLens — Step 38C.1 consolidated evaluation dashboard

This is an additive, read-only reporting module. It combines the historical experiment summaries, the verified frozen reader and judge records, the first final challenge run (20261215T090452677662Z), the currently authorized deterministic arithmetic checks, and aggregate research UI usage. Earlier software/diagnostic/UAT counts are explicitly identified as owner-reported, not re-executed. It never loads an inference model, changes permissions or edits previous reports or serving code. It writes a new timestamped HTML/JSON snapshot. The final challenge remains failed (22/25; 8/11 answerables and 14/14 nonanswers), and public release remains blocked. No raw question, answer, operand, evidence passage or event ID is exported.

From the FinLens root, with the original project and all previous packages and local result files intact:

```bash
unzip -o ~/Downloads/FinLens_Step38C1_Consolidated_Dashboard.zip -d .
python -m pytest tests/ -q
python src/build_final_dashboard.py --local-use-confirmed
```

Expected full project suite: 664 tests if all 659 previous tests and the five new tests are present. The builder checks the recorded first final evaluation and authorization/code provenance; it fails closed if prerequisites are missing or changed. It uses the existing historical verifier and reads prior summary files. It does not rerun past model experiments or claim independent financial verification. The supplied final summary was checked for internal consistency against the evaluation definition. The dashboard is a standalone local HTML report, not a change to the chatbot's historical dashboard route.

Open the exact path printed as `dashboard`, or use the following command on macOS:

```bash
open "$(ls -t data/processed/extraction/mvp_evidence_approval_v1/consolidated_eval_dashboard_v1/*/index.html | head -1)"
```

Stop if a verification error occurs; do not bypass the checks. The output is an owner-only static snapshot; not a production monitoring system. Rebuild to refresh counts. Keep previous reports for the portfolio history; review any artifact before sharing it publicly. Only the simulated prototype, not the live financial research application, is intended for public demonstration at this stage.
