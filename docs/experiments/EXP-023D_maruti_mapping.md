# EXP-023D — Maruti assisted current-quarter mapping

## Objective
Map nine core consolidated income statement metrics across 12 quarterly filings. Use checksum-bound visual transcriptions when native parsing cannot reliably map an entire row. This is a pragmatic portfolio-corpus choice, not automated OCR.

## Method
Review original rendered statement pages, identify current-quarter column and INR million header; preserve original values; normalize to INR crore (divide by 10). Compare native only if row number, exact label and all numeric columns pass strict parsing. Reject conflicting valid readings. Check revenue + other income = total income; income - expenses + share of associate and JV profit = PBT; PBT - tax = period profit.

## Development result
12/12 filings; 108 candidate records; 108 visual fallback, no eligible native matches; 36 exact arithmetic checks. 8/8 isolated tests passed. Four image-only pages; remaining eight text-layer pages contain difficult extraction artifacts. No claim of independent accuracy. Zero native conflicts is vacuous because no native reading passed.

## Limitations and next decisions
Source-hash gate ties candidates to earlier uploaded files, not independently verified source identity. Later comparative amounts differ for some periods; retain original current-quarter as-reported figures, review notes and version reconciliation before comparing. Comparative columns, EPS, annual statements and other financial data remain pending. Independent visual review and held-out benchmarking needed. Private register and output must not enter Git or public/cloud deployment without applicable clearance. No external inference or new OCR.
