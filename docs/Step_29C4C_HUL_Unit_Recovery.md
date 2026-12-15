# Step 29C.4C — Recover missing HUL segment unit evidence

## Scope
This is a narrow correction to the candidate extraction stage, not approval of any financial facts or usage rights. It preserves the previous v1 outputs and writes a new `hul_other_v2` directory. No source modifications, external calls or database writes.

## Evidence reviewed (physical PDF page numbers, 1-based)
- FY2023–24 Q3 standalone segment: page 5 explicitly says “Rs in Crores.” Current-quarter segment revenue 15,188, PBT 3,432 and total assets 75,724 agree with workbook cells D18, D29, D37.
- FY2023–24 Q4 consolidated segment: page 10 omits the unit. Adjacent consolidated statements explicitly say “Rs in Crores” on pages 9 and 11. Page 9 matches current-quarter PBT 3,419 and annual PBT 13,926; page 11 matches year-end assets 78,499 and 73,087. Workbook C27/I27 and C35/D35 match. This supports an inferred unit, not an explicit segment header. Prior-year PBT differs by one crore between the segment and income tables; preserve original values for reconciliation. The original source hashes, sheet names, PDF pages and checked anchors are recorded with every recovered candidate. Both PDF and workbook hashes must match and anchors must agree; otherwise quarantine. All raw file and JSONL hash checks from v1 remain.

## Authoring run
All 12 uploaded HUL workbooks processed: 48 additional statement sheets, 5,894 candidates, including 156 explicit companion-PDF header candidates and 135 inferred cross-statement unit candidates. All 5,603 old records match exactly; 291 new candidates. Combined with unchanged income statement output: 7,759 candidates on 72/72 sheets. Five new isolated automated tests passed. Combined suite on Mac expected 135 tests; not run in authoring environment.

## Execute
`python src/extract_hul_other_v2.py --local-use-confirmed` only for permitted local use. Use v2 as replacement for v1 in future normalization, not as an additional dataset; keep v1 for audit. All records remain pending review and not approved for ingestion. EXP-020 comparison is not yet complete. Cash flow opening/closing balances, section mapping, restatements, notes, EPS and independent numeric validation remain open. No source permission is conferred by this review.
