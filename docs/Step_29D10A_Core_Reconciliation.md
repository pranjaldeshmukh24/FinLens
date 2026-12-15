# Step 29D.10A — Core financial reconciliation (EXP-024B)

## Purpose
Create a separate local register of the 180 source-reviewed quarterly targets. Do not overwrite any original observations, or approve any facts. This is a bounded development exercise, not a financial audit or independent human review.

## Evidence and decision
- 170 exact available candidate comparisons and two exact-target recoveries (172 in total).
- Eight Reliance combined-profit values pass both current-quarter identities (PAT + associate/JV share = combined profit; owners + non-controlling interest = combined profit).
- For each FY25 and FY26 filing, the third numeric column in the frozen combined-profit row is the corresponding prior-year quarter. All eight comparative values agree with the corresponding earlier source reading. The prior-year column interpretation relies on the earlier reviewed statement headers and frozen recovery results. FY24 older statements report profit for the period equal to continuing operations with no discontinued-operations profit for the current quarter; their rows also include associate/JV profit earlier in the statement. A provisional filing-specific alias is supported for these eight targets only. It is not a universal PAT synonym or a conclusion about comparable business scope.
- Preserve HUL continuing/discontinued operations, HDFC interest earned versus industrial revenue and attributable net profit, and Maruti original reporting versions. Retain all original source/recovery records, original units, locators, and review flags. No general cross-period or cross-company calculations are allowed in this new register yet. Future version must implement explicit comparability decisions; this script does not change the earlier pilot.
- Retain 34 conflict groups, including 29 in scope (26 substantive, three apparent precision artifacts) and five outside scope. No conflict resolution, value overwrites, or latest-version preference here.

## Execute
From FinLens root, run `python -m pytest tests/ -q` then `python src/reconcile_core_metrics.py --local-use-confirmed` only where local use is permitted. Requires the prior packages and the same reviewed Mac JSON outputs. The input digest guard will reject any changed output; do not bypass it. If files changed intentionally, review and refresh digests through a new version. Checksums prove byte consistency, not official source identity or accuracy. Output: `data/processed/extraction/core_reconciliation_v1/`. Share summary.json and reliance_profit_bridges.json for review. Keep raw and processed data private.

## Validation
Eight new isolated tests passed. Reconstructed integration using six actual uploaded input JSONs and all 60 checksum-matched source PDFs/workbooks passed: 180 targets, 172 exact-target matches, eight provisional aliases, eight prior-year bridges and 16 arithmetic checks, 34 conflict groups retained. The complete Mac test suite has not been run here. This does not resolve source identity, independent human review, operation scope, comparative restatements, HUL conflicts, annual/narrative or external processing rights. No new approved facts or network calls.
