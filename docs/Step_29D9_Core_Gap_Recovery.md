# Step 29D.9 — Core gap recovery (EXP-024A)

Baseline: 180 targeted current-quarter values, 170 available candidates with exact source-reading agreement, 10 gaps. The original source readings were frozen in Step 29D.8B. This is a targeted development exercise, not held-out or independent human validation.

## Method

- TCS Q3 FY25: preserve the valid first-column value on the two previously rejected rows, after checking the exact label, column count, dates, consolidated heading, file hash and frozen visual reading. Do not repair corrupt comparative tokens.
- Reliance FY25–FY26: recover the wrapped combined profit row, retain its literal metric as `profit_after_tax_including_associate_jv_share`. Check current-quarter PAT plus associate/JV share and owners profit plus non-controlling interest independently against the reported combined total. The equivalence to `profit_for_period` is proposed, not approved by this script.
- Recompute the saved candidate review queue and comparison against the original frozen reference. Fail closed if mismatched; quarantine individual recovery failures. Never overwrite upstream observations, groups, or reference readings. The output is a separate candidate overlay and must not be ingested.

## Development results

Tested the recovery function on the nine original, checksum-matched PDFs and the ten actual gap references. 10/10 source values recovered, 2 exact-target TCS candidates and 8 literal Reliance candidates pending equivalence. All 16 current-quarter Reliance arithmetic checks matched. Eight new isolated tests passed. Full Mac register integration remains untested. No API calls or approved facts. The 170 original matches and the 10 recovery values must not be reported as independent corpus-wide accuracy.

## Local run

`python -m pytest tests/ -q` (expected 264 if all previous tests installed)

`python src/recover_core_gaps.py --local-use-confirmed`

Output `data/processed/extraction/core_gap_recovery_v1/` contains summary.json, recovered_candidates.json, unresolved.json. Keep private. Review failures before reconciliation. No cloud writes.
