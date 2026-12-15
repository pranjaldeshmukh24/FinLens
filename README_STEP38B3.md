# Step 38B.3 — Bounded comparison and calculation engine

Additive local-only package. The prior 15-record retrieval manifest, frozen datasets and evaluation reports remain unchanged. The four newly reviewed revenue records are accessible **only as operands of the specified pairs**, not via general retrieval. No LLM, models, external network calls, new data downloads, public deployment or investment advice. Owner review is AI-assisted and not independent.

## Run from the FinLens project directory

```sh
python -m pytest tests/ -q
python src/compare_financial_pairs.py --local-use-confirmed authorize
```

Only after personally verifying the filings and accepting the narrow scope, type `AUTHORIZE FOUR LOCAL PAIRS`. The command reconstructs the source-bound Step 38B.2 packet, checks the exact recorded packet SHA-256, verifies all four pass decisions and binds their hashes to an authorization in `data/processed/extraction/mvp_evidence_approval_v1/comparison_authorization_v1/authorization.json`. The original decisions and permissions are not edited. A changed packet, held or missing review, or changed grant stops the engine. Existing authorization is not overwritten. Do not edit decision files to force a pass; request a versioned correction if required.

```sh
python src/compare_financial_pairs.py --local-use-confirmed check
```

Expected 10/10 diagnostic checks: six supported operations with source locators, four blocked operations. References come from the owner-review figures; this is not an independent holdout. Share only this aggregate summary. No raw content in summary.

Optional local-only result inspection (contains operands, source paths and values; do not share publicly):

```sh
python src/compare_financial_pairs.py --local-use-confirmed calculate P1 absolute_difference
python src/compare_financial_pairs.py --local-use-confirmed calculate P2 side_by_side
python src/compare_financial_pairs.py --local-use-confirmed calculate P3 reported_yoy_growth
python src/compare_financial_pairs.py --local-use-confirmed calculate P4 reported_yoy_growth
```

Supported pairs: P1 FY24 consolidated total assets TCS/Reliance, P2 FY25 consolidated revenue from operations TCS/Reliance; side-by-side or absolute difference. P3 TCS and P4 Reliance FY24 to FY25 reported revenue growth, rounded to two decimals using Decimal and ROUND_HALF_UP. Reported growth is not organic or constant-scope growth; acquisitions are disclosed in qualifiers. Cross-sector totals are arithmetic comparisons only, not relative business performance or advice. No unsupported periods, currency conversion, arbitrary operands, forecasts or company ranking. No UI integration yet; that will follow after the actual-corpus check.

Files added: `src/compare_financial_pairs.py`, `tests/test_compare_financial_pairs.py`, this README. Tests use synthetic fixtures; the actual evidence check runs on the owner machine.
