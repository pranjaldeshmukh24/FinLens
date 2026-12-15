# EXP-011 — Unified local pipeline pilot

## Objective
Make the existing retrieval, evidence gate and calculation components callable through a single interface for repeatable offline evaluation. No external API or database writes.

## Prior confirmed observations (Mac, 8 Dec 2026)
- EXP-009: 29 combined unit tests passed; 7/7 synthetic scenarios in dry run and live run; 2/2 actual Groq responses accepted, 5 scenarios skipped API. This is a fixed synthetic development suite, not a population accuracy or cost estimate. Actual token/latency traces not yet independently reviewed.
- EXP-010: 44 combined unit tests passed; 10/10 scenario outcomes across the two chunk variants. TCS YoY growth 9.65%, QoQ 5.38%, difference INR 6,219 crore, profit-to-revenue ratio 19.50%, and missing-metric abstention. Existing retrieved traces used; no independent evaluation of calculation-specific retrieval yet.

## Method
Reuse cached BGE model and validated local indexes. Use the same query embedding for both strategies; default top-K 5 and company filter inferred from restricted grammar, optionally disable filter. Explicit calculation operation; independently retrieve the current and comparison/denominator operands. Deduplicate candidate chunks by ID for evidence selection, preserve original per-operand ranks. Use existing evidence gate and Decimal arithmetic. Store a unique run trace including input, parsed intent, per-search rankings, outcome, fact IDs, dataset fingerprint, model and stage timings. Only complete verified facts can be used.

## Results
54/54 automated tests passed in authoring environment (44 previous and 10 new); the new tests use simulated model and synthetic fixtures, not actual BGE ranking. Mac smoke tests pending. No API attempts in this pipeline. No general accuracy claim. Timings include shared encoding/ranking and decision time but exclude model/index loading; no latency advantage claimed.

## Limitations and next action
Supported lookup grammar is narrow and calculations require an explicit operation flag. Calculation search uses up to K results per operand, not K overall; evaluate retrieval by operand and deduplicated evidence budget. Cross-filing, units, negative bases, natural-language routing, multi-company requests and broader safety validation remain pending. Synthetic Groq integration remains separate from real data. Local development only while source rights are pending. Next: verify on Mac, design development gold dataset and reserve held-out examples before tuning; score retrieval and answer outcomes independently.
