# EXP-005 — V4 extraction quality benchmark

## Hypothesis
A configurable, coordinate-based extractor can preserve financial rows sufficiently well to support a curated local RAG pilot.

## Method
Manually transcribed 24 rows (six each from TCS, HUL, HDFC Bank and Reliance) from visually inspected source PDF pages. Compared their labels (case/whitespace insensitive), all numeric values and ordered periods, consolidated basis, INR and crore default unit; known duplicate candidates fail the row check. Source SHA-256 and exact V4 row locators checked. Numeric cell score uses manually located candidate rows, including a known duplicate, so it is not an end-to-end retrieval score. Examples intentionally include difficult cases and are not random or held out. Maruti quarantined and excluded from numeric scoring. Only selected monetary rows tested, not all units, hierarchies or notes.

## Results
- 249 numeric candidates in V4 across four filings; 95 flagged; fifth filing quarantined.
- 20/24 exact rows (83.3%); 104/108 numeric cells (96.3%).
- TCS 4/6, HUL 6/6, HDFC Bank 5/6, Reliance 5/6.
- 8/12 flagged benchmark rows passed.
- 89 individual facts from passing rows are available for private local validation only.
- Failure modes: invalid numeric characters, incomplete wrapped labels, duplicates.

## Decision
Time-box parsing improvements. Preserve V4 and restrict prototype evidence to verified local facts; expand with cleaner official structured sources and independently validate. Use synthetic data for cloud testing until rights are cleared. No corpus-wide accuracy, table recall, latency, or production readiness claim. Neither source permissions nor full corpus coverage are established. Keep benchmark and financial data out of public Git history; `datasets/private/` and `data/processed/` should be ignored. Do not reuse this development set as an independent held-out RAG benchmark.
