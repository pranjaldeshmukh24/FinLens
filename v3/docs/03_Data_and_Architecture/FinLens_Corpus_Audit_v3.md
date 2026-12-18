# FinLens corpus audit

Source provenance, coverage and evidence quality

Version 3.1 candidate — 18 December 2026

Private research candidate. No production authorization. Real model inference and independent pilot results not yet available.



## Corpus status

75/75 complete PDFs; 0 partial; 5,879 searchable pages; 25,902 passages; 285 consolidated financial records.

| Company | Full / planned | Indexed pages | Partial filings |
| --- | --- | --- | --- |
| HDFCBANK | 15/15 | 1997 | None |
| HINDUNILVR | 15/15 | 922 | None |
| MARUTI | 15/15 | 833 | None |
| RELIANCE | 15/15 | 930 | None |
| TCS | 15/15 | 1197 | None |

All six previously partial annual reports received and verified byte-for-byte against the original catalog. All 75 report slots now have full originals indexed; 5,879 of 5,891 pages have searchable content. See annual-import-verification.json for the six exact fingerprints.

Original inventory has 195 planned slots: 75 P0 (15 annual, 60 quarterly) and 120 P1 presentations/transcripts. P1 is not the currently serving corpus. Complete PDF does not imply every page/table is readable or numerically verified.



## Acquisition and reconciliation

Prefer issuer PDFs and official archive references; 12 HUL quarterly workbooks supply 36 matching cell records. Original catalog identifies each slot, reporting end, URLs, file fingerprint and page count. Resolve duplicate/restated versions explicitly, preserve original numbers and accounting scope. Public availability does not establish redistribution rights.



## Extraction and evidence audit

| Audit method | Records | Interpretation |
| --- | --- | --- |
| Amount magnitude in indexed page | 207 | Not row/basis confirmation |
| Second OCR pass | 18 | OCR is fallible |
| AI reading of statement image | 24 | Human verification still required |
| Workbook cell match | 36 | Exact cell/label evidence |
| Total | 285 | Consolidated series, not all line items |

The numerical register carries comparability flags, including 45 flagged records in the prior snapshot. Review HDFC merger effects, Maruti amalgamation/restatements, income vs revenue semantics, standalone/consolidated basis, units, periods and source versions. Reject unsupported arithmetic rather than fabricating inputs.



## Coverage and audit trail

The corpus fingerprint for this snapshot: a8cca35045411eeee2ed0e44f8a430cd16cbda1b749a9945d3e3e551213dbe2c.

The updated inventory preserves all 195 original slot rows and appends coverage, page count, indexed chunks, current fingerprint and URLs. Selected-page packets are not marked full. Ingestion verifies SHA and page counts, preserves the raw originals and re-trains the local 96-dimensional LSA vector index. Free-form table QA needs wider structured extraction and independent verification.

Sources: product/benchmark/corpus-complete/; product/data/coverage.json; product/data/catalog.json; product/data/financial.json; product/benchmark/results.json; product/benchmark/replay.json; product/benchmark/fresh-first-run.json; V3_STATUS.md. Historical sources and exact artifacts are in this handover.
