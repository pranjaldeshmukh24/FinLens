# EXP-025F — Targeted layout-aware narrative passage recovery

## Objective
Prevent merged columns, page spreads and table cells from becoming narrative evidence. Use the existing purposive 59-page packet; not a representative or independent evaluation.

## Findings and method
All 15 packet PDF byte hashes and 59 selected text hashes matched. Native text comparisons were diagnostic only, not a reading-order oracle. Six pages were visually inspected: HDFC FY24 p470 (coherent selected segments), HUL FY26 p43, Maruti FY25 p24, Reliance FY25 p7, TCS FY26 p53 (interleaved columns or spreads; Reliance also mixes a table), and TCS FY25 p200 (corrupted numeric encoding outside a usable foreign-exchange-risk passage). 53 sample pages still need visual review.

Ten bounded column/section crops and one exact slice of previously recovered native text were visually compared with the relevant source regions. Normalize whitespace only. Freeze source/page/candidate IDs, region coordinates or offsets and passage hashes. Preserve actual reporting context and do not infer consolidated basis for management commentary. Do not repair corrupted digits by guessing. Retain all other pages and the original quarantine classifications.

## Result
Actual packet-only integration: 11 passages across five companies and six report pages, 10 crops and one recovered-text slice. Eight new isolated tests passed. Original full-PDF hashes must be checked on the user's Mac; no source identities or rights independently cleared. No page-level approval, independent accuracy measurement, new verified facts, calculation authorization, network calls or ingestion. No raw text included in the shipped register. The output remains local/private.

## Decision
Use this bounded set as candidate evidence for an MVP, pending explicit local-use and content approval. Expand section-aware extraction only as required for narrative question coverage. Keep TCS FY25 encoding recovery and all remaining sample/corpus pages in backlog. No claim that all 519 unflagged pages are usable. The next step is a deliberately bounded evidence approval and dataset assembly gate, not unrestricted corpus ingestion.
