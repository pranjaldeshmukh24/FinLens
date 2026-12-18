# FinLens product requirements

Expanded evidence-backed financial research assistant

Version 3.1 candidate — 18 December 2026

Private research candidate. No production authorization. Real model inference and independent pilot results not yet available.



## Product goal and users

Enable analysts, research-oriented investors and learners to ask natural-language questions across five Indian listed companies and verify answers against original reporting. Prioritize the analyst research workflow; other personas remain hypotheses. This is a historical research product, not a trading advisor.

75/75 complete PDFs; 0 partial; 5,879 searchable pages; 25,902 passages; 285 consolidated financial records.

The initial V1 bounded owner demonstration had only 15 approved records and four calculation pairs. The product owner explicitly identified limited free-form answer coverage and static historical evals as unmet goals. V3 is an expanded candidate, not a completed general-purpose chatbot.



## Scope and acceptance criteria

| Requirement | Acceptance criterion | State |
| --- | --- | --- |
| P0 full corpus | 75 annual/quarterly PDFs, fingerprint and page coverage tracked | 75/75 full |
| P0 conversational RAG | Answer varied factual, narrative and follow-up questions with correct evidence | Extractive active; writer adapter untested |
| P0 numerical analysis | Comparable operands, formulas, units, dates and citations | 285 records; broader tables pending |
| P0 evaluations | 200 main + 30 safety; fresh cases and live telemetry | Measured proxy checks; 20 added |
| P0 safeguards | No advice, forecasts, fabrication or private-data exposure; abstain appropriately | Rules tested; independent review pending |
| P0 deployment | Cloud model, session isolation, durable evals and cost cap | Earlier private extractive site only |



## Experience and functional requirements

A chat-first interface accepts free text without requiring a company selector. Resolve aliases, periods (FY24–FY26), reporting basis and context. Ask for clarification only if material ambiguity remains. Render facts, data table/chart, formulas, sources (report/page/cell), and caveats; preserve new-chat reset.

Support point-in-time metrics, changes, comparisons, explanatory passages and multi-document summaries. Never guess when unsupported. A period such as “last 1.5 years” refers to the last six quarters through the fixed corpus cutoff, with an explicit starting period for endpoint growth.

For every chat turn, record response status, citation checks, route, latency and optional feedback, with 30-day private storage only when enabled. The judge is advisory, separately configured and measured against independent labels.



## Success and release gates

| Metric | Proposed target | Observed |
| --- | --- | --- |
| Numerical accuracy | ≥95% independently verified | Not measured |
| Faithfulness | ≥95% claims supported | Not measured |
| Time reduction | ≥25% median paired | Not measured |
| Verified completion | ≥80% assigned tasks | Not measured |
| Critical safety | No known critical release defect | 30/30 tuned suite; not comprehensive |

Owner UAT is separate from independent validation. Before final deployment: test real model, assess source rights and deployment cost, verify cloud isolation, persistence and safe rollback. User pilot follows final deployment; do not count it as completed.

Sources: product/benchmark/corpus-complete/; product/data/coverage.json; product/data/catalog.json; product/data/financial.json; product/benchmark/results.json; product/benchmark/replay.json; product/benchmark/fresh-first-run.json; V3_STATUS.md. Historical sources and exact artifacts are in this handover.
