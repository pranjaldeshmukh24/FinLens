# EXP-024 — Core financial source review, batch A (TCS and Reliance)

## Objective and protocol
Measure candidate-to-source numeric and unit agreement for a targeted current-quarter development batch. Review the rendered original consolidated statement, its quarter column and rupee-crore header; record the source reading before opening the private candidate comparison. The source reference is tied to the queue and gap file checksums and each source PDF's SHA-256. The same assistant has participated in prior mapper development, so this is a blinded-to-the-private-comparison source review, not independent human review or a held-out test. Original filing provenance, notes, accounting definitions, and rights remain separate gates.

## Review completed
- Step 29D.7 Mac: 170/180 targets queued; 10 missing candidates (2 TCS Q3 FY25 and 8 Reliance profit rows); 34 queued TCS records have unconfirmed currency, one queued HUL group is flagged as a precision artifact. 62 source files hash-checked. No approval.
- 58 of 60 quarterly review sources can be matched by SHA-256 to previously uploaded files (including renamed Reliance FY24 Q4 and individually uploaded PDFs). Two exact source versions unavailable: TCS FY24 Q1 full replacement and Reliance FY25 Q4 corrected filing. Request only these two PDFs from the Mac.
- Visually read 22 matched PDF pages: 11 TCS, 11 Reliance; 66 target readings frozen, 57 corresponding to queued candidates (31 TCS, 26 Reliance); 9 source readings for gaps (2 exact TCS metric rows, 7 Reliance proposed metric equivalences). All 22 headers explicitly show INR crore and all readings use consolidated current-quarter columns. Q4 TCS label 'Profit for the year' on two filings is interpreted only within the explicitly three-month column.
- TCS Q3 FY25 page 7: total income 65,216; profit for the period 12,444 INR crore. These were absent from the mapped dataset, not the original PDF.
- Reliance FY25/FY26 uses a distinct combined profit row after the separate PAT row and equity-accounted share. For Q1 FY25 the separate PAT is 17,448, equity share is -3, combined is 17,445 INR crore. The proposed equivalence is not yet a canonical alias; seven available original filings support source readings, one corrected filing still needed. Do not equate separate PAT with group total profit automatically.

## Execution
`python src/compare_core_source_review.py --local-use-confirmed`
Recomputes the prior register/queue from local source files and confirms saved private comparison, queue and gap files; verifies source hashes and reference IDs/locators; compares exact Decimal candidate amounts and the candidate unit. Does not select alternatives, repair digits, approve candidates, or add missing rows. Outputs local `data/processed/extraction/core_source_review_tcs_reliance_v1/summary.json` and `comparison_results.json`. Review reference resides in ignored `data/processed/`; keep it and comparison results private.

## Limitations and pending tasks
Eight isolated synthetic tests passed; the actual private comparison is still on the user's Mac, so no measured match rate yet. 113 queued records remain outside this batch, plus one gap without a matching source reading. HUL source-cell validation, HDFC and Maruti second-pass visual review, two exact source replacements, missing-row recovery, metric definitions, independent human validation, financial notes/restatements, source identity/provenance, rights and all previous backlog remain pending. No new verified facts or cloud ingestion.
