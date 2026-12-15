# EXP-025A — Annual report page discovery

## Objective
Locate the likely consolidated income statement, balance sheet, cash-flow statement, changes in equity and relevant narrative sections in all 15 annual reports, before attempting numerical or narrative extraction.

## Method
Reuse the raw JSONL and annual geometry manifest from Steps 29C.3 and 29C.5; also use the existing annual recovered pages from Step 29C.6C. Verify source and output hashes and page binding. Score heading proximity, metric signals, numeric-row signals and reporting-basis hints; penalize contents pages. Preserve every signal in a local audit and rank up to eight distinct pages per category per report. Missing categories and flagged pages remain review work. OCR is a discovery signal only. Never classify an entire report as validated just because its headings were found.

## Output
`data/processed/extraction/annual_discovery_v1/summary.json`, `review_queue.json`, `all_signals.json`. No raw narrative text is copied into these new outputs. No source modifications, numerical facts, external requests or approval.

## Tests and limitations
Nine new tests passed, including synthetic manifest integration and source-change rejection. Actual 15-report Mac integration has not run. Heading and numeric heuristics are not measured page-level precision/recall. The top eight are triage candidates, not an exhaustive statement or narrative index. Reporting basis and full section boundaries require visual checks. Missing or stale recovery is an error, not a reason to bypass provenance. Next: review the page queue, confirm original source page images, map annual core metrics and reconcile full-year vs Q4, then extract selected narrative with page/section provenance.
