# Step 29C.3 — Full corpus raw extraction

## Goal
Create a reproducible local raw extraction layer for 75 PDFs and 12 HUL XLSX companions. This is not financial fact approval or the table-layout experiment. The previously verified pilot data stays untouched.

## Run
From the project root and activated virtual environment, run `python -m pytest tests/ -q` then `python src/extract_corpus_raw.py --local-use-confirmed` only for sources whose applicable terms permit local processing. The confirmation is not permission clearance. Optionally add `--company HINDUNILVR` (or any of the five manifest tickers) to run smaller batches. No new dependencies are required. The default all-company run processes 87 sources sequentially. Ctrl-C is safe for finished sources; re-run the command to reuse completed, checksum-matching outputs. Partial/error sources are retried. Do not run concurrent copies. A run can take substantial time on image-heavy annual reports.

## Outputs
`data/processed/extraction/corpus_raw_v1/` holds one JSONL per source and companion metadata with hashes; `manifest_all.json` and `summary_all.json` for the default run, or company-specific summaries. Source metadata includes slot ID and expected period, not independently verified identity. PDF records include page number, dimensions, raw text and heuristic routing flags. Excel records include worksheet name, merged ranges, raw cell coordinates, values, types, number formats and cached formula values if present. No formulas are executed. Formula caches can be stale and absent. Blank cells are omitted, not converted to zero. No normalization or numerical inference. The current workbook reader uses normal mode for merged-cell metadata and caps worksheet iteration at one million cells. Page errors are recorded; a low-text page is a visual-review candidate, not confirmed scan. Financial keyword matches are candidates, not reliable table detection. OCR, table row segmentation, cross-source comparison, header/units and basis validation, corrected filings, narrative extraction evaluation and golden QA remain future work.

## Checks
Six isolated automated tests passed in the authoring environment. Smoke-tested the uploaded TCS Q4 FY2025–26 PDF (25 page records; 19 financial-keyword candidates) and HUL Q1 FY2025–26 workbook (4 sheets, 198 nonempty rows, 763 nonempty cells). These counts measure extraction mechanics only. Full 87-file execution and validation pending on Mac. All extracted data remains local and pending review; do not ingest or transmit to external models until applicable permissions allow it.
