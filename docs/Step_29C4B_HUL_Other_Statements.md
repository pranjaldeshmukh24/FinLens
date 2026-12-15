# Step 29C.4B — HUL other structured statements

Continue EXP-020 using the existing checksum-bound raw extraction, without changing income-statement outputs. This is a source-format extraction stage, not a financial accuracy benchmark.

## Run

From the FinLens root in the active virtual environment:

```bash
python -m pytest tests/ -q
python src/extract_hul_other_statements.py --local-use-confirmed
```

Only run for permitted local processing. No network, external inference, embeddings, or database writes. The flag is not an assertion of public-use rights.

## Design

Identify segment, balance sheet (including BL aliases) and cash flow sheet names and check corresponding statement titles, explicit INR crore header and date columns. Preserve signed numeric source cells, original row labels, section hierarchy, period headers, source SHA-256, worksheet and cell coordinates. Financial flows retain reported period duration; segment assets/liabilities and balance sheet values are point-in-time. Retain original segment period column so duplicated March quarter/year balance values are not mistaken for distinct economic facts. Cash opening/closing balances have explicit measurement roles within the original cash-flow period. No cross-filing deduplication or metric mapping yet. Skip unlabeled numeric rows and nonnumeric/formula cells rather than guessing. Cash components after closing balance and notes are out of scope. Quarantine entire sheets if required metadata or terminal total is missing.

## Authoring run (uploaded workbooks, not the Mac run)

- 12 workbooks, 24 existing income sheets skipped; 46 other sheets extracted, 2 quarantined; no workbook errors.
- 5,603 new candidate records: 3,450 segment, 1,006 balance sheet, 1,147 cash flow. 2,721 standalone, 2,882 consolidated; 3,049 duration-column and 2,554 point-in-time records. Cash opening/closing roles remain in duration columns pending normalization.
- 7 isolated unit tests passed.
- Quarantined: FY2023–24 Q3 Segmental Standalone, FY2023–24 Q4 Segmental Consolidated; no explicit INR crore header in raw worksheet data. Compare corresponding PDF statement and source evidence before recovering; no assumed unit.
- With Mac-confirmed income candidates: projected 7,468 candidate records across 70 of 72 sheets. These are repeated source observations, not unique verified facts.

## Output

`data/processed/extraction/hul_other_v1/{candidate_facts.json,sheet_review.json,summary.json}`. Existing income output remains untouched. Full metric mapping, scope/restatement reconciliation, independent value/metadata review, omitted notes and other cells, PDF comparison and latency measurement remain pending.
