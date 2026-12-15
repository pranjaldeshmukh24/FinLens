# Step 38B.2 — Bounded comparison readiness

Local owner review only. No model loads, API calls, new downloads, financial calculations, or permissions granted. Preserve all prior evidence and evaluation snapshots. This package adds files only.

## Run from the FinLens project directory

```sh
python -m pytest tests/ -q
python src/prepare_comparison_review.py --local-use-confirmed
open data/processed/extraction/mvp_evidence_approval_v1/comparison_readiness_v1/review.html
```

The generator reconstructs the frozen approval/chunk lineage (including the original 75 source file hashes) and binds six candidates to the existing eligible queue. It selects two prior local-retrieval-only asset records and four unapproved revenue records, across four annual reports. The initial summary contains no financial values, local paths or review notes. The review HTML and packet JSON contain local evidence; keep them private and out of Git/public hosting. `prepare` is idempotent for the same packet; it does not overwrite existing output.

## Owner review

Open each source link in the HTML (PDF page numbers are physical, 1-based). If your browser does not open a file link, open the listed file manually and go to that page. Compare the original label, value, units/conversion, date/duration, basis, group/operating scope and reporting version. Review relevant accounting notes, restructuring, discontinued operations and restatements. For growth, check the FY24 value against the FY25 comparative column; hold when unclear or different. Cross-sector totals are arithmetic comparisons only, not a basis for investment recommendations.

```sh
python src/prepare_comparison_review.py --local-use-confirmed --review
```

For each pair type `pass` only if you personally checked the required evidence; otherwise `hold`. Enter a specific page/note reference and explanation (or hold reason). `quit` stops; rerun to resume. Previously recorded decisions are not overwritten. If a decision needs correction, preserve it and request a versioned correction rather than editing the file. The terminal prints a summary without raw evidence/notes. Share only that summary. A recorded pass is an owner attestation, not independent review or a permission grant. All calculations, cross-company comparisons and expanded retrieval remain disabled until a separately reviewed bounded authorization and implementation are created.

Pairs: P1 TCS vs Reliance FY24 consolidated total assets; P2 TCS vs Reliance FY25 consolidated revenue from operations; P3 TCS FY25 vs FY24 revenue growth; P4 Reliance FY25 vs FY24 revenue growth. Do not substitute gross revenue/total income for revenue from operations. No forecasts, stock prices, rankings or advice.

Files added: `src/prepare_comparison_review.py`, `tests/test_prepare_comparison_review.py`, `README_STEP38B2.md`. Test fixtures are synthetic; the real corpus is verified on the owner's machine.
