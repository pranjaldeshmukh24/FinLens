# EXP-021 — Generalized PDF geometry candidate pass

Status: development implementation; full local quarterly execution pending. Not an accuracy result.

## Hypothesis
A coordinate-preserving row candidate pass can generalize across filing layouts more effectively than manually fixed column coordinates for every PDF. The pass is intentionally an intermediate representation; it does not assign financial periods, basis, units or canonical metrics. Compare against the earlier fixed-layout pilot only after independently labeling reference rows and metadata.

## Method
Read the existing raw-corpus-v1 manifest and bind each original PDF and raw JSONL to their recorded SHA-256. Select pages with the financial candidate flag, but send low-text and possible encoding pages to distinct review routes. Extract word positions using pdfplumber, group by vertical midpoint, retain ordered tokens and top-origin bounding boxes, and flag neighboring numeric fragments without joining them. A candidate row requires two number-shaped tokens and alphabetic text. Preserve every extracted geometry row and raw screening routes for all pages. No assumed financial metadata or auto approval. Page-level and document errors are tracked. Completed checksum-bound outputs can be reused. Default scope is the 60 quarterly PDFs; annual pass is separate. HUL PDF outputs are retained for paired comparison with Excel, not added as duplicate financial facts.

## Authoring checks
Six isolated unit tests passed (number formats, centered labels, fragment preservation, row grouping, route priority and skipped pages). Single-page smoke checks against previously uploaded pilot PDFs using pdfplumber 0.11.9:

| Filing | Page | Geometry rows | Candidate rows | Route |
|---|---:|---:|---:|---|
| TCS FY26 Q4 | 9 | 70 | 43 | extract_geometry |
| HUL FY26 Q1 | 5 | 59 | 39 | extract_geometry |
| HDFC FY25 Q4 | 9 | 52 | 27 | extract_geometry |
| Reliance FY26 Q1 | 11 | 60 | 33 | extract_geometry |
| Maruti FY25 Q4 | 5 | 0 | 0 | not_selected_by_screening |

Maruti page 5 is known from the previous pilot to contain a corrupted text layer; missing the financial keyword illustrates a screening false negative. No reference-row accuracy measured. No OCR, cloud writes, or API calls.

## Evaluation and next steps
Run on Mac and inspect manifest and summary, route distributions, numeric candidate rows and errors. Sample pages from both selected and unselected routes; check known missed Maruti page and other encoding/scan pages. Measure independently labeled table/page recall and precision, exact numeric cell match, row/column and metadata accuracy, per-page/document latency. Preserve full page header context, section hierarchy, wrapped labels, source periods, notes, currency and reporting basis in next-stage mapping. Single-value rows, numeric-only rows and arbitrary narrative with numbers are not reliably classified by the heuristic. Multi-column annual pages may merge unrelated lines; coordinate retention permits later correction. Dashes are not interpreted as zero, numeric fragments not merged. Never treat candidate count as unique facts or index unvalidated candidates. Complete EXP-020 paired Excel/PDF evaluation separately. Local source restrictions apply; cloud and external transmission not cleared.
