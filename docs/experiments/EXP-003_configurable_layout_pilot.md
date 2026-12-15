# Configurable financial extraction pilot

Status: development pilot, not a release gate pass. V1 and V2 remain unchanged.

## Hypothesis
A shared coordinate-based engine with layout configurations can reconstruct financial rows whether labels are on the left or in the center. Joining near-adjacent numeric fragments within a single cell may recover split numbers while preserving an audit trail.

## Test scope
- TCS Q4 FY2025–26, PDF pages 9–13 (financial tables 9–11, narrative 12–13).
- HUL Q1 FY2025–26, PDF pages 5–7 (financial tables 5–6, narrative 7).
- Layout and period configuration manually calibrated to these exact PDF hashes; no general automatic layout detection.
- All data local, pending rights and accuracy review. No database or API writes.

## Initial observations (development environment)
TCS: 110 numeric candidate rows, 14 flagged. HUL: 73 numeric candidate rows, 27 flagged. These are counts, not accuracy metrics. HUL page 5 candidate values include Sale of products 16,296 / 15,497 / 15,416 / 62,175; Sale of services 27 / 26 / 30 / 113. Both use flagged fragment reconstruction. Page 6 includes segment revenue, results and point-in-time assets/liabilities; row-level time semantics need validation.

## Remaining issues
Labels may contain fragmented words or wrapped lines; headings are not verified hierarchy. Units and period semantics must be checked per row, especially EPS, dividends and balance-sheet metrics. Invalid characters are not silently replaced. Blank cells and dashes are distinct. Source notes require explicit association. Results are not held-out or representative of all companies. A shared engine with two configurations is not a general-purpose automatic parser.

## Next
Run on Mac, compare exact selected rows, values, units and period associations with the original PDF; measure held-out accuracy and coverage on HDFC Bank, Reliance and Maruti before bulk extraction. Keep unapproved content out of RAG.
