# Step 29D.6 — Unified candidate register

Combine the five candidate outputs, not their summaries alone. Expected observations from the Mac summaries: 9,501. HUL uses normalized V1 only (income V1 and other V2 upstream), TCS uses V2 only. Do not mix earlier versions.

Run `python src/build_candidate_register.py --local-use-confirmed` from FinLens after tests. Outputs: `data/processed/extraction/unified_candidates_v1/{observations,groups,conflict_review,summary}.json`. Keep the output private. Original files are unchanged. If an error occurs, stop and inspect it; any previous output directory is not evidence that the latest run succeeded.

The common schema retains all original source observations and groups only identical financial metadata keys. It does not conflate banks' interest income with industrial revenue, total profit with attributable profit, or missing units with verified INR crore. HUL differences at most 0.00000001 crore are flagged as precision-artifact candidates, not rewritten or approved; other values are preserved. No financial fact is independently verified by this operation.

Eight synthetic tests passed (including all five input adapters with 60 fixture sources and a source-change negative test). Grouping was also tested on the actual uploaded 34 HUL conflict groups. The full actual five-company candidate files reside on the Mac; the 9,501-record run has not yet been executed in this environment. No new dependencies or external calls.
