# EXP-024C — Core financial comparability review

## Objective and product decision
Separate numeric agreement from permission to compare values. A matching amount does not establish a comparable accounting basis. This is a conservative offline review queue, not a financial approval engine or an accuracy benchmark. Keep the existing pilot unchanged.

## Inputs and run
Use the exact reviewed Step 29D.10A `reconciled_candidates.json`, `reliance_profit_bridges.json`, and `conflicts_retained.json` under `data/processed/extraction/core_reconciliation_v1/`. Canonical JSON hashes bind the reviewed inputs; changed inputs stop execution. This step does not reopen or rehash original PDFs. Previous source-hash validation is inherited, not repeated. Run `python src/review_comparability.py --local-use-confirmed` from FinLens after extracting this package. Outputs are local and private under `data/processed/extraction/core_comparability_v1/`.

## Policy
- Quarterly growth requires same company, metric, unit, basis, duration and appropriate interval; negative/zero base, reporting-version differences, and mismatched explicit continuing-operation scope block calculations. Unknown scope requires review.
- HDFC June 2023 vs later quarters crosses the known merger boundary: block direct growth. Other HDFC periods still need comparability review.
- HUL continuing-operation vs unspecified/other scope is blocked; identical scope alone does not establish comparable accounting treatment. Preserve all source values.
- Maruti original-vs-comparative version differences require review; no automatic restatement selection.
- Eight Reliance prior-year bridges provide evidence for specific provisional aliases, not approval of a universal alias or growth.
- Cross-company review enumerates only same canonical metric, same quarter pairs. Bank vs nonbank income is blocked; the other pairs need review. Metric names such as HUL sale of products and industrial revenue are not automatically equated.
- Independent financial validation, source identity, reporting scope, and rights remain separate gates. No pair is executable; no candidate is approved. No arithmetic output is generated.

## Development run (actual uploaded core register and bridges, previous unified conflict upload)
180 records; 165 QoQ, 120 YoY, 228 same-metric cross-company pairs = 513. Blocked: 66; further review: 447; permitted: zero. QoQ 5 blocked/160 review, YoY 7/113, cross-company 54/174. Hard reasons: 6 merger-boundary, 14 scope mismatch, 48 banking definition (reason counts overlap). Eight prior-year profit bridges attached to their specific YoY pairs. The 34 conflict groups are all retained: 20 segment notes, 6 other in-scope substantive notes/measurement, 3 precision review, 5 outside scope. The 1e-8 INR crore precision threshold only classifies possible artifacts; no rounding or overwriting. Ten isolated tests passed; the exact file-path run succeeded using copies of the uploaded data. Not a full Mac suite run. No network calls, costs, approvals or cloud ingestion.

## Next
Review actual HUL notes (especially Foods and discontinued operations), HDFC merger notes, Maruti comparative changes, and remaining metric definitions; create evidence-backed decisions rather than automatically allowing the 447 review pairs. Review source identity/rights and independent human approval before creating a limited approved dataset. Annual/narrative and broader coverage remain separate tasks. Keep raw and derived financial artifacts out of public GitHub.
