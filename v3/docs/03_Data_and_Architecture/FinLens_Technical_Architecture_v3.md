# FinLens technical architecture

Data, retrieval, generation, evaluation and operational boundaries

Version 3.1 candidate — 18 December 2026

Private research candidate. No production authorization. Real model inference and independent pilot results not yet available.



## System overview

Architecture: official filings → SHA-256 + provenance → PDF/workbook extraction and selective OCR → paragraph/row-aware chunks + structured financial register → keyword BM25 and 96-dimensional LSA vectors → query routing + evidence sufficiency → deterministic calculation or retrieved passages → optional local LLM synthesis → structural checks, source links and separate judge → live event store/evaluation dashboard.

75/75 complete PDFs; 0 partial; 5,879 searchable pages; 25,902 passages; 285 consolidated financial records.



## Components and interfaces

| Layer | Implementation | Boundary |
| --- | --- | --- |
| Evidence | ingest.py; data/catalog, coverage, chunks, financial | Exact file hash and explicit basis |
| Retrieval | retrieval.mjs; train.py; core.mjs | Company/FY filters; rerank; lexical and LSA |
| Calculation | numbers.mjs | Verified operands and formula; no generated arithmetic |
| Model adapter | models.py; /api/model | Local cached Qwen or installed Ollama; fallback |
| UI | web/app.mjs, worker.mjs | Chat, sources, tables, reports and evals |
| Storage | server.py; SQLite on Mac, D1 private site | Loopback / user partition, consent, retention |
| Offline | benchmark/; evaluate_generation.py | Frozen refs, per-case scores and hashes |



## Generation, reliability and safety

Local synthesis requests JSON claims with source ID and exact supporting quote. Validate IDs, quote substrings, literal numeric tokens, lexical overlap and restricted phrases. These are necessary but insufficient for semantic accuracy; mark generated prose unverified, keep original extract, and fall back on invalid model output. The writer cannot override deterministic calculations. Handle unknown company/date, insufficient evidence, conflicting basis, advice, prompt injection and unsupported operations.

Separate writer and judge model identities. The three-dimensional rubric checks support, relevance and completeness; agreement with owner/proxy labels is not semantic validation. Historical Qwen judge missed all five proxy failures and both smoke-review failures. Require calibration with balanced independently labeled pass/fail/uncertain examples and measure missed failures.



## Deployment and reproducibility

Private hosted version is extractive and stores consented session events. V3 local candidate is not remotely deployed or model-verified. No paid provider in the shipped path; actual local model availability, throughput and memory depend on user machine. Cloud-hosted generative path requires supported compute or a vetted provider, secret storage, cost limits, tenant isolation and monitored fallback.

Keep benchmark snapshots immutable. Re-run exposed references after index change but label replay. New challenge authored from passages before evaluation; no independent human review. Record model digest, prompt version, index hash, parameters, timing and cost. Roll back to prior verified release if a new evaluation or operational gate fails.

Sources: product/benchmark/corpus-complete/; product/data/coverage.json; product/data/catalog.json; product/data/financial.json; product/benchmark/results.json; product/benchmark/replay.json; product/benchmark/fresh-first-run.json; V3_STATUS.md. Historical sources and exact artifacts are in this handover.
