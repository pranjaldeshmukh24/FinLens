# EXP-010 — Deterministic financial calculation pilot

## Hypothesis
Using decimal arithmetic on complete, verified retrieved operands improves reproducibility and prevents unsupported arithmetic relative to asking a language model to calculate. No LLM comparator has been run; this is a functional pilot, not a measured improvement.

## Method
Reuse Step 26 local retrieval traces and Step 27A evidence checks. Explicit structured operation and reporting period; derive YoY/QoQ comparison date, require both operands from the same filing and (for period comparisons) the same benchmark row. Consolidated INR crore only. Reject conflicts, missing/partial operands and incompatible metadata. Percentage operations require a positive denominator; negative-base growth requires a separate financial convention. Use Decimal with 40-digit working precision and round half up to two decimals. Ratio is labeled by numerator and denominator, not automatically a standardized net profit margin. No cloud calls.

## Development tests
15 calculation unit tests passed; all 44 tests across Steps 24–27C passed in authoring environment (synthetic/mocked tests; no live Groq or real embedding execution in this run). Mac execution pending. The expected local sample calculations are TCS Q4 FY2025–26 revenue YoY +9.65%, QoQ +5.38%, YoY change INR 6,219 crore; profit for the period divided by revenue from operations 19.50%. Both chunk variants should support these calculations if all operands appear intact in the existing filtered trace. Actual trace results pending.

## Limitations and decision
This script consumes precomputed retrieval traces, not unrestricted natural-language requests. It does not normalize units, infer metric aliases, compare different filings, verify restatements independently, or calculate from negative/zero bases. Same-filing comparison is a conservative proxy, not a guarantee of accounting comparability. Do not equate development tests with full-corpus accuracy. Source usage rights remain pending. Step 27B live/dry-run Mac results not provided. Keep all earlier backlog items open. Future work: query decomposition, targeted retrieval per operand, explicit comparability policy, broader calculations, held-out tests and integration with generation/output validation. Preserve result, formula, operand fact IDs and citations in local traces.
