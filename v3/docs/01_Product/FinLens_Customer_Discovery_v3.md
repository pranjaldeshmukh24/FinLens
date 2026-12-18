# FinLens customer discovery

Research plan, owner observations and post-deployment pilot

Version 3.1 candidate — 18 December 2026

Private research candidate. No production authorization. Real model inference and independent pilot results not yet available.



## What is known

Owner feedback in V1: preferred conversational input and comparison-first layout; the previous narrow chatbot could not answer a broad HDFC profit-growth question and did not meet the intended continuous evaluation requirement. V2/V3 changes address that direction. This is owner feedback, not market validation.

No independent interview or real-world pilot result has been supplied. The previous 5–8 discovery interviews remain open; schedule the 10–20-person real-world pilot after final deployment as requested.



## Research hypotheses and screening

| Hypothesis | Evidence to collect |
| --- | --- |
| Analysts lose time finding comparable report facts | Last real task, tools, elapsed time and rework |
| Citation trust matters more than fluent prose | Source verification actions and confidence |
| Cross-period comparisons are high-value | Frequency, errors, reporting basis and preferred formats |
| Refusals are useful when justified | Whether the user can recover with clarification |

Recruit people who recently used corporate filings, including users satisfied with current tools. Avoid requiring friends to be positive. Consent, anonymous notes, no holdings/client records, optional separately consented audio.



## Interview guide

Ask: What did you last research? Which report and period? How did you find the number? Which ambiguities mattered? How did you verify it? What was slow or risky? Which tools worked? Show the working product without coaching and ask the participant to complete one task. Record behavior and exact pain points, not stated interest alone.



## Pilot protocol — deferred until deployment

Use 10–20 consenting participants, randomize task order AB/BA and counterbalance matched prompts. Pair manual document research with FinLens; time includes verification. Set a five-minute cap and count timeouts as failures. Use at least 30 assigned tasks if feasible; record all assigned tasks (the bundled starter scorecard supports one matched pair per participant, extend it before a multi-task study).

Use a source reviewer for numerical claims and a second independent reviewer for claim support. Reconcile disagreements. Report denominators and paired completion selection effects. Targets: numerical accuracy ≥95%, faithfulness ≥95%, median paired time reduction ≥25%, verified completion ≥80%.

Record task ID, cohort, timing, verified completion, correct/checked numbers, supported/checked claims, feedback and observed friction. Preserve anonymized observations and group failures into extraction, retrieval, calculation, interpretation, UI and safety. No fabricated results.

Sources: product/benchmark/corpus-complete/; product/data/coverage.json; product/data/catalog.json; product/data/financial.json; product/benchmark/results.json; product/benchmark/replay.json; product/benchmark/fresh-first-run.json; V3_STATUS.md. Historical sources and exact artifacts are in this handover.
