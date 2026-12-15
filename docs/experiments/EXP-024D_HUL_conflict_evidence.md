# EXP-024D — HUL conflict evidence

## Objective
Distinguish changes in reporting scope, display precision and substantive differences. Preserve all original observations, never automatically approve them.

## Method
Reconstructed the 7,759 HUL candidates from the original 12 workbooks using the earlier extractors, then matched all 97 referenced observation IDs across the 34 conflict groups. Rechecked actual source cell, row label, workbook checksum and numeric value. Bound the evidence review to the exact conflict queue and four reviewed PDF checksums. Note review is frozen, not automatically inferred from text. The development run used a regenerated HUL-only observation subset; Mac uses the full unified register.

## Findings
- 20 Foods groups have one distinct value per reporting phase (before FY26 Q3 reporting and from FY26 Q3 onward). Q3 FY26 PDF pages 7 and 13 describe the Ice Cream demerger effective 1 Dec 2025 and discontinued operations from 1 Apr 2024 to 30 Nov 2025. FY26 Q4 PDF page 41 explicitly excludes Ice Cream from its consolidated segment presentation. Earlier FY25 Q4 and FY26 Q2 notes describe the proposed scheme subject to approvals. These findings support separate version/scope tags, not a proof of every segment definition or a universal alias.
- 3 near-identical profit groups have identical whole-crore displayed values and tiny stored differences (1e-12 to 2e-12 crore). Proposed display equivalence only; original values retained.
- 4 balance sheet groups exhibit offsetting +3 current / -3 noncurrent liabilities and corresponding changes in other financial liabilities. Reclassification hypothesis, cause not confirmed.
- 1 expenses group has stored 35,865.15 vs 35,865, both displayed as 35,865. Not a floating point artifact and not merged.
- 1 cash-flow group: loans given to others, 0 vs -11 crore; unresolved.
- 5 outside scope retained.

## Results
34 groups, 97 source observations, 11 affected workbook checksums, four note PDF checksums, zero approvals. Eight isolated tests passed. No calculations enabled, no API or network use. This is a targeted same-assistant review and not independent financial approval. Resolve remaining scope/notes/measurement issues; review HDFC and Maruti reporting versions, TCS/other flags, annual/narrative and all previous backlog. No original data overwritten.
