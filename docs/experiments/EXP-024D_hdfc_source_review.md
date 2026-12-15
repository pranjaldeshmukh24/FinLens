# EXP-024D — HDFC core source reread

## Method
Visual reread of the 12 consolidated quarterly statement pages, bound to the exact source SHA-256 and blinded queue. Three rows per filing: 1 interest earned, 3 total income, 16 net profit attributable to group (after minority interest). Source unit is INR lakh in the first two quarters, INR crore in the remaining ten. Normalize lakh by dividing by 100. Preserve both amounts, units, page, column and row. Freeze readings before regenerating candidate values.

## Results
36 source readings (6 lakh, 30 crore); 12/12 source hashes matched. Eight new isolated automated tests passed. Isolated regeneration of HDFC mapping yielded 156 candidates and 72 exact arithmetic checks; all 36 queue observation IDs reproduced and all 36 original/normalized value and unit comparisons matched. Mac full saved-register integration pending.

## Limitations and decision
Same assistant participated in mapping and reread; not independent human validation or held-out accuracy. No new approved facts. Keep the HDFC merger and reporting scope flags, original filing provenance, and local-only restriction. No network calls. Compare the exact saved register on the Mac; retain any mismatches and never overwrite data to force agreement.
