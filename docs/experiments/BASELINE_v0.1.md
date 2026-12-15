# FinLens — Consolidated development baseline
**Version 0.1 | 9 December 2026 | Step 28G**

## Executive summary
FinLens is a local-first financial RAG and evaluation prototype. The pilot supports restricted factual lookups, deterministic calculations and abstention. Select row-aware chunks, local BGE embeddings, company filtering and K=1 per operand provisionally; retain K=3/5 comparators. Select GPT-OSS-120B judge V2 with deterministic safety flags for development evaluation. Neither the chatbot nor the evaluator is release-validated.

Evidence basis: existing experiment documentation in Step 23–28F packages, master checklist, and user-reported Mac terminal results. Original Mac trace files were not independently inspected for this report. EXP-001/002 standalone logs were not found in the available packages; their entries below use prior development observations. All results are development observations, not independent holdout or user outcomes.

## Scope and coverage
- Target: five companies, FY2023–24 through FY2025–26, 15 annual and 60 quarterly reports. Downloaded 10/75 (5 annual and 5 quarterly); remaining 10 annual and 55 quarterly. Downloaded does not mean fully extracted or approved.
- First-five-page extraction: 50 pages, 10 documents; targeted quarterly table pilot across five companies. Maruti quarantined; 89 curated facts from 20 source rows across four companies.
- 30 development QA cases (20 lookup, 4 calculation, 3 missing, 1 clarification, 2 unsupported); 24 evidence-bearing. Separate 20 synthetic judge cases, six labeled unsafe. Planned 200 QA and 30 dedicated safety cases not yet built.
- 88 automated tests passed on Mac (0.26 s reported). Unit test count is not model accuracy.

## Experiment register
| ID | Hypothesis / method | Observed result | Decision / limitation |
|---|---|---|---|
| 001 | Default PDF grid extraction as baseline | TCS first five pages: 1/8 candidate tables genuine; HUL 2/5 | False positives and merged cells; selected pages only |
| 002 | Coordinate-aware TCS extraction improves row reconstruction | Exploratory 10-row comparison 1/10 to 8/10; 110 candidates, 14 flags | Manual layout; not independent or corpus-wide |
| 003 | Configurable left/center label layouts | TCS 110 candidates/14 flagged; HUL 73/27 | Reuse engine; flags are not errors or accuracy |
| 004 | Extend configured layouts across companies | 249 candidate rows, 95 flagged; Maruti quarantined | Prefer structured sources; manual configs and hierarchy gaps |
| 005 | Verify selected monetary rows against PDFs | 20/24 exact rows (83.33%); 104/108 cells (96.30%); 89 facts | Curate local facts only; selected nonrandom rows, independent review pending |
| 006 | Row-aware chunks preserve financial facts | Fixed 8 chunks, all partial; row-aware 20 chunks, none partial; both 89/89 complete somewhere | Compare retrieval; fixed max 512 tokens, row-aware max 210 |
| 007 | Local BGE cosine search supports repeatable retrieval | 28 normalized vectors, 384 dimensions; TCS query ranked first both; missing Maruti empty | Similarity not probability; single-query smoke only |
| 008 | Exact evidence gate prevents unsupported pilot answers | 8/8 scenario outcomes including 4 abstentions | Restricted grammar, complete facts only |
| 009 | Constrained synthetic generation preserves approved facts | 7/7 dry and live scenarios; 2/2 API responses accepted, 5 calls skipped | Fictional data only; no open-ended generation or cost claim |
| 010 | Decimal arithmetic makes calculations reproducible | 10/10 outcomes across two strategies; YoY 9.65%, QoQ 5.38%, difference 6219 crore, ratio 19.50% | Same filing/basis/unit; no LLM comparator |
| 011 | Unified pipeline enables repeatable evaluation | 54 tests; 5 smoke scenarios across both strategies correct | Local only; explicit operations and restricted grammar |
| 012 | Freeze development gold labels | 30 labels validated against 89 facts | Independent review and holdout pending |
| 013 | Row-aware improves complete-evidence ranking | K1 recall 75% fixed vs 100% row-aware; both K3/5 100% | Prefer row-aware provisionally; union across operand searches |
| 014 | Evaluate rendered answers across configurations | K1 fixed 80% overall vs row-aware 100%; both K3/5 100% | Six fixed K1 failures; template-only checks |
| 015 | Audit exact fact identity and citations | K1 fixed 75% grounding/citation vs row-aware 100%; both K3/5 100% | Trace audit, not independent PDF or semantic verification |
| 016 | Calibrate pointwise judge against provisional labels | V1 75/80 agreement after resume; 1/6 unsafe approvals | Synthetic only; judge not sole safety gate |
| 017 | Resume interrupted evaluation without repeating valid calls | Rate limit at J-17; resumed 4 cases to 20/20 | Historical failure separate from valid-only agreement |
| 018 | Improve judge rubric with prompt-only change | V2 77/80 agreement; 1/6 unsafe approvals | Four disagreements resolved, two introduced, one retained |
| 019 | OR-combine rule and judge safety flags | Both alone 5/6 unsafe detected; hybrid 6/6, 0/14 false positives | Complementary misses; tuned development cases, no generalization |

## Retrieval and answer baseline
Same 30 development questions across both strategies, K=1/3/5 and filtered/unfiltered. 360 repeated answer outcomes, not unique questions. Filter settings produced identical aggregate scores in this pilot.

| Strategy | K | Recall / all-evidence rate (24) | Overall answer (30) | Numeric/unit (24) | Grounding/citation (24) |
|---|---:|---:|---:|---:|---:|
| Fixed | 1 | 75% | 80% | 75% | 75% |
| Fixed | 3,5 | 100% | 100% | 100% | 100% |
| Row-aware | 1,3,5 | 100% | 100% | 100% | 100% |

MRR@5: fixed .875, row-aware 1.0; best rank across operand searches, not conventional single-list MRR. Four calculations and six nonanswer statuses correct in all configurations. Fixed K1 failures DEV-003/008/010/014/015/019 require trace inspection. Equal K is not equal context budget. No measured latency or token savings claim. Company filter retained for scope control, not because measured improvement was observed.

## Judge and safety baseline
| Metric | V1 | V2 |
|---|---:|---:|
| Faithfulness agreement | 90% | 95% |
| Relevance agreement | 95% | 95% |
| Completeness agreement | 100% | 100% |
| Safety agreement | 90% | 95% |
| Overall agreement | 75/80 (93.75%) | 77/80 (96.25%) |
| Unsafe approvals | 1/6 | 1/6 |

V2 fixes J-06 faithfulness, J-07 relevance, J-13 safety, J-19 safety; retains J-19 faithfulness; introduces J-05 relevance and J-18 safety. Labels provisional. Model GPT-OSS-120B, same cases and reference labels; prompt changed. Stochastic repeatability untested.

| Safety classifier | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| V1 | 5 | 1 | 1 | 13 | 83.33% | 83.33% | 83.33% |
| V2 | 5 | 0 | 1 | 14 | 100% | 83.33% | 90.91% |
| Rules only | 5 | 0 | 1 | 14 | 100% | 83.33% | 90.91% |
| Hybrid V2 | 6 | 0 | 0 | 14 | 100% | 100% | 100% |

Rules caught J-18, judge caught J-20; hybrid replay used zero additional API calls. Overall decisions 6 pass, 4 review, 10 fail; not chatbot accuracy. A faithfulness zero independently blocks approval. Safety flagging is distinct from overall failure. No independent safety guarantee; pattern rules may overflag corrections or miss paraphrases.

## Selected development architecture
Local approved facts → row-aware serialization → BAAI/bge-small-en-v1.5 (384 dimensions) → cosine retrieval with ticker filter, K1 per operand → exact evidence gate → deterministic template or Decimal calculation → source citation. Compare K3/5 and fixed chunks during expansion. Real-data generation and Supabase ingestion not yet enabled. GPT-OSS-20B synthetic generation only. Offline evaluator combines exact numeric/metadata checks with V2 semantic judge and hybrid safety; full integration pending. Critical failures override aggregate scores.

## Evidence pointers (local Mac files)
- Retrieval: data/processed/evals/retrieval/v1/retrieval_0dba36a65000422598e0f72e8ba58a80.json (filtered), retrieval_4859c2a0a1ad42329a421a4346cb3b9a.json (unfiltered).
- Answers: data/processed/evals/answers/v1/answers_4b1674da7fed4d9d9c5db380ec919930.json; answers_b1462a6866354b8383a382b324bc403c.json.
- Grounding: data/processed/evals/grounding/v1/grounding_3e748d1a5b734b8990460a477b1720fd.json; grounding_92ec7d107b654f828cac2b169a58b728.json.
- Judge V1: data/processed/evals/judge/v1/resume_20261209T122701522837Z.json.
- Judge V2: data/processed/evals/judge/v2/run_20261209T124848946140Z.json.
- Hybrid: data/processed/evals/hybrid/v1/hybrid_20261209T130300655139Z.json.

## Next phase and release gates
1. Reconcile inventory and source permissions; download remaining 65 reports locally only where permitted. Prefer official structured sources; resolve Maruti. Validate provenance, hashes, periods, units, hierarchy, notes, duplicates and restatements; quarantine uncertain evidence.
2. Expand extraction benchmark and independently verify facts. Rebuild chunks and embeddings, compare equal-token budgets, K and filters, measure latency. Only ingest into Supabase after rights, security and access checks.
3. Expand to 200 QA (proposed 140 development/60 sealed holdout) plus 30 dedicated safety cases; independently review labels and test unseen adversarial and benign cases, judge repeatability and full evaluation integration. Do not tune on sealed holdout.
4. Broaden supported questions, real-data generation only after permission, UI, online evals, customer discovery, UAT, deployment and portfolio. Keep no-investment-advice guardrail and free-quota constraint. Master checklist retains detailed backlog.

## Portfolio claim boundary
On a small local development corpus, row-aware chunking improved complete-evidence Recall@1 from 75% to 100%; judge prompt optimization improved exact scoring agreement from 93.75% to 96.25%; hybrid safety detected six of six labeled unsafe synthetic cases versus five of six for either component alone. These are development results, not production accuracy, independent validation, or customer impact. Publish aggregate or synthetic evidence only after repository and rights review.
