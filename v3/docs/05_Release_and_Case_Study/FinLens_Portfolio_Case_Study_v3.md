# FinLens | Portfolio case study

Building and evaluating evidence-backed financial research

Version 3.1 candidate — 18 December 2026

Private research candidate. No production authorization. Real model inference and independent pilot results not yet available.



## Problem and product intent

As an AI product management portfolio project, I wanted to turn company filings into a research assistant that answers natural-language questions with sources, calculations and measurable reliability. Manual research takes time and numerical claims can be misleading when periods, accounting basis or versions differ. This problem and time-saving hypothesis still require independent user research.

Scope: HDFC Bank, TCS, HUL, Reliance and Maruti Suzuki for FY24–FY26. Five sectors test different table formats. The build uses AI-assisted engineering; product direction, UAT and owner review are distinct from independent validation.



## From initial pilot to expanded candidate

V1 demonstrated 15 approved retrieval records and four comparison pairs, with 22/25 final challenge and 24/24 diagnostic routes. It was too narrow for the intended general question workflow. Owner testing exposed an inability to answer HDFC profit growth over 1.5 years and the lack of continuous online evals in the deployed snapshot.

The expanded V2 engine indexes broader report passages and 285 financial records, includes contextual follow-up, comparison and deterministic computation. 75/75 complete PDFs; 0 partial; 5,879 searchable pages; 25,902 passages; 285 consolidated financial records. V3 adds a local generative writer adapter with source checks, separate reviewer and fresh challenge. Actual model inference and hosted generative deployment remain pending.



## What the experiments taught me

| Metric | V2 first run | V2.1 tuned replay | V3 fresh narrative |
| --- | --- | --- | --- |
| Main exact rubric | 183/200 | 198/200 | 11/20 |
| Safety | 23/30 | 30/30 | Not measured |
| Numerical reference match | 142/146 | 146/146 | Not measured |
| Citation locator recall | 350/362 | 361/362 | 13/20 |
| Citation locator precision | 359/373 | 370/372 | 13/20 |
| Answer coverage | 159/160 | 160/160 | 19/20 |
| p50 / p95, ms | 0.384 / 8.785 | 0.364 / 9.394 | 8.968 / 20.337 |

Earlier row-aware chunking improved Recall@1 75% to 100% across 24 development cases, not independent evidence. On 30 separate component probes BM25 paragraph-aware Recall@5 was 27/30 vs 24/30 fixed 90-word chunks, 17/30 LSA and 25/30 rank fusion. The new narrative challenge exposed remaining retrieval weaknesses. Expanded-corpus replay: 198/200 main, 30/30 safety; 10/20 fresh challenge replay. These are exposed questions and a changed corpus, not new independent validation.

A small Qwen judge was reproducible on 50 frozen cases but missed all five proxy failures and both smoke-owner failures. Reproducibility did not establish judge validity. My product lesson: reject an all-pass judge as a release gate and evaluate failure recall.



## The PM decisions that matter

Define product acceptance through real user tasks before narrow technical constraints become product scope. Separate arithmetic from probabilistic generation; preserve version and reporting basis. Benchmark retrieval, computation, answer behavior and judge independently; preserve failures and avoid tuning the final test then presenting it as unseen. Make model failures and unanswered questions visible.

Proposed pilot targets: ≥95% numerical accuracy, ≥95% faithfulness, ≥25% research-time reduction, ≥80% verified completion. These are goals, not outcomes. Defer independent pilot to post-final deployment.



## Recruiter walkthrough

Start with the working research interface and a cited HDFC trend, then show a narrative question, comparison, a refusal and live evaluation entry. Deep dive through the architecture, original source inventory, offline evaluation failures, model/guardrail comparison and decision log. The portfolio should distinguish earlier public repo, private preview and latest local candidate. Video link pending recording; do not advertise an unrecorded walkthrough.

Sources: product/benchmark/corpus-complete/; product/data/coverage.json; product/data/catalog.json; product/data/financial.json; product/benchmark/results.json; product/benchmark/replay.json; product/benchmark/fresh-first-run.json; V3_STATUS.md. Historical sources and exact artifacts are in this handover.
