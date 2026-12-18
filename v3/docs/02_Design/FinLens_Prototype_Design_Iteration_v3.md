# FinLens interaction design

Chat-first research, evidence inspection and evaluation visibility

Version 3.1 candidate — 18 December 2026

Private research candidate. No production authorization. Real model inference and independent pilot results not yet available.



## Design decision

Remove mandatory company picker and preserve natural-language input, optional starters, contextual follow-up and source navigation. Recognize that a scripted design prototype demonstrates flow only; it cannot prove model intelligence. The real app uses the corpus and traces.



## Key flows

| Screen | Interaction | Acceptance |
| --- | --- | --- |
| Research home | Ask free text or select starter | No mandatory company selector |
| Answer | Summary, chart/table, formula and sources | Visible scope and confidence limitations |
| Follow-up | Carry relevant entity/period; clear on new chat | No cross-session leakage |
| Reports | Filter/search; inspect page; import original PDF | Show complete vs partial and hash checks |
| Evaluation explorer | Live activity, frozen benchmark, fresh challenge, experiments | Show failures, search, export and manual review |
| Unsupported context | Decline advice; clarify or abstain | Do not invent data |



## Owner observation and next usability test

Earlier UAT passed the bounded interface scenarios but the owner found natural-language coverage insufficient. The updated prototype includes a clearly marked scripted demo and routes to the private working research preview and public historical evaluation explorer. V3 local launcher provides the latest candidate.

For the post-deployment pilot, test one core lookup, one growth calculation, a narrative question, a multi-company comparison and an intentionally unsupported query. Record completion, source verification and confusion. Avoid claiming production readiness based on visual quality.

Sources: product/benchmark/corpus-complete/; product/data/coverage.json; product/data/catalog.json; product/data/financial.json; product/benchmark/results.json; product/benchmark/replay.json; product/benchmark/fresh-first-run.json; V3_STATUS.md. Historical sources and exact artifacts are in this handover.
