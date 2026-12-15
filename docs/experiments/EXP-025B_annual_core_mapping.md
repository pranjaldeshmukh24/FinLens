# EXP-025B — Annual core statement mapping

## Goal and scope
Use the reviewed annual statement packet to produce a narrow, source-bound candidate register: seven metrics per report, 15 reports, 105 current-year values and 105 prior-year observations. This is assisted mapping, not a general parser or independent accuracy benchmark. Keep the 35 FY2022–23 comparative observations out of the three-year serving scope.

## Method
- Verified packet hashes, 151 page mappings, and the annual discovery queue hash. The packet manifest reports 151 original-versus-packet render checks; this run did not independently repeat all of those checks.
- Identified the original PDF pages for the consolidated income statement, balance sheet and cash flow statement in all 15 packets. Some PDF pages contain two printed pages.
- Selected the first and second year columns explicitly. Seven metrics: total assets, revenue from operations (HDFC: interest earned), total income, profit for period (HDFC: profit attributable to group), net operating, investing and financing cash flow. HUL annual revenue from operations is not the quarterly sale-of-products metric.
- Read 102 rows from native text, and visually transcribed three TCS FY25 rows with corrupt digits in the text layer. Preserve the raw row text including encoding corruption; do not make a universal glyph replacement rule. Current and comparative values in those three rows were visually checked. Other values are reviewed native-text readings, not independent human-verified values.
- Normalize Maruti INR million to INR crore using Decimal; other statements report INR crore. Preserve signs and both original and normalized amounts. Assets are point in time; all other selected metrics are 12-month duration flows.
- Keep original and comparative reporting versions separate; use the filing-specific source hash, original PDF page, period and column to derive the observation ID. FY26 HUL revenue and total income are continuing operations, including the displayed FY25 comparatives. FY26 HUL total profit is total as reported. Other scopes require further review.
- Local script checks each original source hash and page count and matches the frozen full text row (whitespace and case normalization only). For the three visual exceptions it matches the original corrupted text anchor, not a corrected number from the native text. A text-anchor check is not independent numeric verification. No approval or execution permissions are enabled.

## Development results
- 15 packet hashes matched, 151 packet pages, queue digest matched; all 105 selected rows found. 102 native row readings and 3 visual encoding exceptions.
- Six original annual PDFs available from the earlier Archive.zip matched the manifest hashes and all 42 selected full row anchors. The other nine original PDFs must be checked on the Mac; the full Mac run is not yet confirmed.
- Nine isolated automated tests passed.
- 105 current-year candidate observations; 105 prior-year observations (70 in scope, 35 out of scope).
- 70 in-scope original-versus-subsequent comparisons across the two annual transitions: 64 exact numerical agreements and six differing values. This is numeric agreement, not approval of comparability or accuracy.

| Company | FY of observed value | Metric | Original INR crore | Later comparative INR crore |
|---|---|---|---:|---:|
| HUL | FY25 | Revenue from operations | 63121 | 61328 |
| HUL | FY25 | Total income | 64138 | 62345 |
| Reliance | FY24 | Net investing cash flow | -114301 | -113581 |
| Maruti | FY25 | Total assets | 131971.8 | 131016.3 |
| Maruti | FY25 | Net operating cash flow | 16136.2 | 16180 |
| Maruti | FY25 | Net investing cash flow | -14456.1 | -14499.9 |

HUL differences are consistent with the previously investigated continuing/discontinued operations reporting change. The Reliance and Maruti annual differences require review of the relevant notes; offsetting Maruti cash-flow deltas are not proof of cause. No values are overwritten, and matching figures may still have non-equivalent reporting definitions.

## Local run
```bash
python -m pytest tests/ -q
python src/map_annual_core.py --local-use-confirmed
open data/processed/extraction/annual_core_v1/
```
Expected: 321 tests if all previous 312 are installed; 15 original source checks, 105 row anchors, 105 current and 105 comparative candidates, 70 version pairs. If a source hash, row anchor or other validation fails, investigate rather than bypass. The script writes no new outputs until all 15 source checks pass; any earlier output should be treated as stale after a failed rerun.

Keep `datasets/private/annual_core_readings_v1.json` and the generated outputs out of GitHub. Verify `.gitignore` and do not send these records to third-party APIs without clearance. Upload only summary.json and version_review.json for the next private review if comfortable. No new network calls, database writes, or ingestion approval.

## Deferred work
Independent human source review; exact metadata and source identity/rights approval; annual vs quarterly reconciliation with like-for-like metrics and reporting versions; broader balance sheet, cash flow, equity and notes coverage; unresolved comparative differences, narrative section mapping, and all prior deferred tasks. The 105 targets are not full financial statement coverage. Never infer annual revenue or profit by summing incompatible quarters. Keep current-year and comparative values distinct.
