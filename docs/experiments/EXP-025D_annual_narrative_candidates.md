# EXP-025D — Annual narrative candidate extraction

## Objective
Expand FinLens beyond numerical lookups with source-bound narrative evidence for management discussion, risk management, business overview, financial notes and segment information.

## Method
Reuse existing raw annual extracts and recovery manifests; verify source hashes, output hashes and discovery queue consistency. Recompute heading signals across all pages (not only the top-eight shortlist). Select each non-contents narrative heading hit plus the following page, deduplicating by document/page. Preserve original text and original PDF page numbers, selection reasons, text method and text hash. Use raw text if unflagged, screened PDFium recovery for flagged pages, and existing OCR only as a review candidate. Flag possible contents, low prose, mixed/table-heavy pages, text encoding issues, OCR and recovered-native pages. No paragraph restructuring or chunking yet. All output is pending review. Candidate classification does not establish semantic accuracy, complete section coverage or valid evidence.

## Development results
Seven isolated tests passed (including synthetic 15-report manifest integration, stale source rejection, duplicate selection, text preservation and metadata-only review queue). No real full-corpus narrative execution or manual relevance audit performed. Mac execution is required. No network calls, new OCR execution, external APIs, embeddings, cloud ingestion or approvals.

## Decision and next steps
Review coverage and a targeted source-page sample before producing narrative evidence blocks. The one-page context expansion is a bounded first-pass heuristic, not section boundary detection. Do not equate page count to number of validated facts or use page-level records as final chunks. Expand missed sections where warranted. Keep source text local and private; only share metadata for this first review. Compare paragraph/section-aware chunking with fixed-size baselines later. Keep financial and narrative evidence types separate, retain source identity and rights review, and do not allow numeric answers from unvalidated narrative tables.
