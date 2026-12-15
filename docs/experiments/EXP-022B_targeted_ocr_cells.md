# EXP-022B — Targeted OCR cell benchmark (development)

## Evidence from EXP-022 pilot (Mac, 9 Dec 2026)
- 146 combined tests passed; PDFium 5.15.2; Tesseract 5.5.5. Pilot JSONL SHA-256 verified against summary: `730339509efe08c83419955a2c8d1c67eee68d2ca377c6bdc8eb32e2c1852c48`.
- All six selected low-text pages had empty native text and required OCR. All six TCS encoding pages passed a basic native screen. This screen does not detect fragmented spacing, residual glyph errors or column alignment; native examples contained fragmented words. Do not equate screen pass with recovery accuracy.
- OCR: 2,671 recognized words, 908 with confidence below 80 (33.99%); mean OCR stage 3.1435 s per page. Native-only mean 0.00212 s on six different pages. Do not report a controlled speedup or word accuracy from these values. The OCR confidence denominator excludes missed words.
- Original Maruti FY24 Q1 and FY26 Q1 page 3 PDFs from uploaded Archive.zip match the pilot source hashes. Visual review confirmed 16 development reference cells (two metrics, four reported periods on each page). FY24 page is consolidated; FY26 is standalone; source amounts INR million, not crore.
- Whole-page OCR baseline: 3/16 exact (18.75%), 10 missing, 3 malformed using conservative token matching in manually located cells; no automatic punctuation/digit repair. FY24 3/8, FY26 0/8. This is a deliberately difficult development subset, not corpus-wide accuracy. Missing numeric columns are the main failure mode here. No independent review or new verified facts.

## Hypothesis and design
Manual cell crops will improve exact numeric recognition on these known difficult scanned pages. Compare saved whole-page 300 dpi PSM 3 against manual cell-crop montage at 300 dpi with autocontrast and PSM 6. This is a configuration comparison, not a single-variable causal test. Manually positioned cells are an oracle upper-bound style experiment; automatic detection is not implemented. Crops may retain gridlines or adjacent row artifacts. Each cropped page uses one OCR invocation; use saved original output for baseline, do not rerun it. Same PDF hashes, same 16 reference values, no external processing. Metrics: exact match across all expected cells, missing/malformed/wrong-value counts, per-page time (excludes manual labeling). Baseline-only authoring run and five isolated tests passed. Live cropped OCR remains untested. Candidate results cannot be promoted automatically to verified facts.

## Decision criteria
Improve exact match substantially (development target >=15/16), review remaining failures against source; if improvement weak, try better cell segmentation or alternate authorized structured filing; retain manual validation for unresolved fields. Even a perfect 16/16 is not evidence of full-corpus accuracy. Need independently labeled unseen HDFC/Maruti cells, native TCS spacing/column recovery, generalized cell detection and full validation before scaling. Preserve previous raw, geometry, and pilot outputs; no cloud writes or additional API calls.

## Run
`python src/benchmark_ocr_cells.py --local-use-confirmed --ocr`
Output: `data/processed/extraction/ocr_cell_benchmark_v1/with_crops.json`. Omit `--ocr` to reproduce baseline-only results. If pilot/source hashes differ, stop and inspect changes. Local processing subject to applicable source terms.
