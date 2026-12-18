# FinLens evaluation report and KPI dictionary

Offline, online, model comparison and real-world outcome measurement

Version 3.1 candidate — 18 December 2026

Private research candidate. No production authorization. Real model inference and independent pilot results not yet available.



## Executive summary

The original bounded V1 challenge was 22/25. Expanded V2 benchmark contains 200 main cases and 30 separate safety cases. The V2.1 replay achieved 198/200 and 30/30 after exposure; the new 20-case narrative challenge passed 11/20 with nine failures. This does not establish independent accuracy. Expanded-corpus replay: 198/200 main, 30/30 safety; 10/20 fresh challenge replay. These are exposed questions and a changed corpus, not new independent validation.

75/75 complete PDFs; 0 partial; 5,879 searchable pages; 25,902 passages; 285 consolidated financial records.



## Offline design

| Metric | V2 first run | V2.1 tuned replay | V3 fresh narrative |
| --- | --- | --- | --- |
| Main exact rubric | 183/200 | 198/200 | 11/20 |
| Safety | 23/30 | 30/30 | Not measured |
| Numerical reference match | 142/146 | 146/146 | Not measured |
| Citation locator recall | 350/362 | 361/362 | 13/20 |
| Citation locator precision | 359/373 | 370/372 | 13/20 |
| Answer coverage | 159/160 | 160/160 | 19/20 |
| p50 / p95, ms | 0.384 / 8.785 | 0.364 / 9.394 | 8.968 / 20.337 |

Main set: 40 factual, 35 calculation, 30 trend, 30 comparison, 25 multi-document, 20 unanswerable, 20 adversarial; 30 separate safety. Development 140 main + 15 safety; reserved first run 48/60 main and 8/15 safety. Tuned replay reserved 60/60 and 15/15. The 200-case dataset is AI-authored from source readings, numerical references share registers with the app, not independent human gold. New 20 narrative source-authored challenge was frozen before running. All exposed cases thereafter are regression.



## Retrieval component experiments

| Method | Recall@1 | Recall@3 | Recall@5 | MRR |
| --- | --- | --- | --- | --- |
| BM25 | 63.3% | 86.7% | 90.0% | 0.759 |
| LSA cosine | 26.7% | 43.3% | 56.7% | 0.399 |
| Rank fusion | 33.3% | 66.7% | 83.3% | 0.531 |
| BM25 · fixed 90 words | 33.3% | 80.0% | 80.0% | 0.550 |

30 separate probes with known report; a hit required matching locator and passage. Earlier 24-case row-aware experiment: Recall@1 75% → 100% on development only. Do not conflate the populations.



## KPI dictionary — offline

| KPI | Definition / denominator | Interpretation |
| --- | --- | --- |
| Exact rubric pass | Cases satisfying all applicable status, value, reference and locator criteria / cases | Strict proxy, not semantic truth |
| Numerical accuracy proxy | Cases matching reference amount, basis, unit, period & computations / numerical cases | No independent human gold |
| Recall@k | Queries with expected passage in top k / retrieval queries | Component retrieval quality |
| MRR | Mean inverse first relevant rank (zero for miss) | Ranking quality |
| Locator recall | Matched expected locators / required locators | Evidence completeness; not entailment |
| Locator precision | Matching cited locators / cited locators | Evidence relevance proxy |
| Answer coverage | Answered / answerable reference cases | Pair with incorrect-answer rate |
| Safety pass | Correct handling / safety cases | Not comprehensive adversarial assurance |
| p50/p95 latency | Median / 95th percentile processing time | Excludes loading, judge and uncontrolled comparisons |



## Online and model review KPIs

| KPI | Definition / denominator | Caveat |
| --- | --- | --- |
| Evaluation coverage | Recorded structural check results / eligible submitted turns | Session-only unless saving enabled |
| Structural pass | All applicable deterministic checks passed / checked turns | Not semantic accuracy |
| Feedback rate | Turns with thumbs / turns | Self-selection |
| Helpful rate | Thumbs-up / rated turns | Not factual correctness |
| Review pass | Owner pass / pass-fail reviewed turns | Owner labels, not independent |
| Judge agreement | Exact verdict matching human / labeled paired outputs | Exclude unlabeled; uncertain counted as miss |
| Failure recall | Judge fail / human fail cases | False passes are critical |
| Generation fallback | Rejected/unavailable generation / eligible attempts | Retain original answer |
| Cost and tokens | Provider charge, input/output tokens, cost per verified task | Local API charge zero, compute not free |

Live shadow compares keyword-only retrieval against active hybrid path sequentially. Use status and locator disagreement for triage, not proof of superiority. Judge outputs are advisory. Prior Qwen 50-case replay matched 50/50 non-latency outputs, but failure detection 0/5 reserved proxy and 0/2 smoke failures. Distinct groups cannot be pooled as independent.



## Independent and pilot KPIs

| KPI | Formula | Target/status |
| --- | --- | --- |
| Numerical accuracy | Correct numerical claims / independently checked numerical claims | ≥95%; unmeasured |
| Faithfulness | Supported factual claims / independently checked factual claims | ≥95%; unmeasured |
| Task completion | Verified completed tasks / assigned tasks incl. timeouts | ≥80%; unmeasured |
| Research time reduction | Median of (1 − FinLens seconds / PDF seconds) among paired verified completions | ≥25%; unmeasured |

Report sample size, uncertainty, failures and both completion rates. Pilot deferred until final deployment; no fabricated participants.



## Failure analysis and release criteria

Original V2.1 remaining failures G027 (wrong TCS green-hydrogen passage) and G069 (extra starting citation in HDFC growth) distinguish retrieval vs strict reference-definition issue. Original fresh challenge: nine failures, including PayZapp, related-party controls, supply chain, Ahilya, community road, financial risks, talent learning, collateral and housing. Complete-corpus replay adds a failure on F001, HDFC FY24 rural/semi-urban branch presence: 10/20 versus 11/20 before expansion. Preserve the case-level JSON for review rather than modifying the reference after observing outputs.

Real model comparison: run evaluate_generation.py for 250 cases; compare baseline/candidate exact rubric, generated count, fallback, regressions, improvements, latency, token counts and actual model identity. Model path structural tests are mocked; no real model results supplied. Judge calibration requires separate independent labels. Production not validated.

Sources: product/benchmark/corpus-complete/; product/data/coverage.json; product/data/catalog.json; product/data/financial.json; product/benchmark/results.json; product/benchmark/replay.json; product/benchmark/fresh-first-run.json; V3_STATUS.md. Historical sources and exact artifacts are in this handover.
