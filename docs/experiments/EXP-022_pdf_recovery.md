# EXP-022 — Native PDF recovery vs local OCR

Status: pilot implementation, no measured recovery accuracy yet.

## Context and hypothesis
The 75 PDFs contain 5,899 pages. Geometry screening routed 3,475 pages to extraction, 1,858 to not-selected, 373 to encoding review and 193 to low-text review. Alternative native extraction may resolve some text-layer failures more cheaply than OCR. Scanned pages with no usable text require rasterization and local OCR. Neither technique guarantees financial accuracy.

## Pilot design
Select the middle low-text page of each of six HDFC/Maruti quarterly reports and six evenly spaced encoding-review pages from TCS FY2024–25 annual report. This is a deterministic diagnostic sample, not a statistically representative or held-out accuracy set. Native PDFium text is screened for at least 40 nonspace characters, no CID/replacement/private-use characters; this is only a usability heuristic. Run Tesseract (English, 300 dpi, PSM 3) on the pages failing that screen. Preserve original source and geometry hashes, 1-based page number, alternate native text, OCR word boxes in rendered-image pixel coordinates, OCR confidence and timings. No automatic joins, numerical corrections, fact approval or cloud ingestion. Native text can pass despite incorrect glyphs or layout; OCR confidence is not financial accuracy.

## Execution
Install local Tesseract if not already present (`brew install tesseract`); check `tesseract --version`. Existing PDFium dependency is supplied by pdfplumber; if missing, install `python -m pip install pypdfium2`. Run `python src/recover_pdf_pilot.py --local-use-confirmed --ocr` for permitted local use. Without `--ocr`, the script performs the native-only pilot. The outputs remain separate from the geometry pass. Both annual and quarterly geometry manifests must exist and match their hashes. No network calls during extraction; installation requires network access.

## Metrics and next gates
Report native-screen pass count, OCR-needed and completed counts, OCR low-confidence words, per-page time. Visually inspect representative pages and independently label table cells before comparing numerical accuracy, metric/period alignment, metadata accuracy, coverage and latency; inspect native-screen false passes and unselected pages. For a fair native/OCR comparison, run both on a fixed reviewed subset where justified. Pilot routes are not a full scan classifier and may miss corrupt text. No automatic merge into candidate facts, no changes to original files. Full recovery of 566 flagged pages and review of 1,858 unselected pages remain pending.

Authoring validation: five isolated unit tests passed; native extraction and rendering smoke test on an existing TCS PDF. Live OCR and actual Mac manifest integration unverified.
