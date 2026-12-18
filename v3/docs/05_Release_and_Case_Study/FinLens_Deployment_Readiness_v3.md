# FinLens deployment readiness

Release decision and verification runbook

Version 3.1 candidate — 18 December 2026

Private research candidate. No production authorization. Real model inference and independent pilot results not yet available.



## Current release decision

GO for private local candidate evaluation. NO-GO for claiming a fully validated public generative research product. 75/75 complete PDFs; 0 partial; 5,879 searchable pages; 25,902 passages; 285 consolidated financial records.

The V1 public GitHub Pages material and earlier hosted bounded application were verified by owner UAT. The V2.1 private extractive site was deployed. V3 generative runtime is implemented in the local candidate only; no real writer inference or cloud generative release has been verified.



## Evidence and gates

| Gate | Evidence / current status |
| --- | --- |
| Complete corpus | 75/75 complete; 0 missing originals |
| Regression | 198/200 main + 30/30 safety (prior exposed replay) |
| Fresh narrative | 11/20 first-run strict checks; 9 failures |
| Latest corpus rerun | Expanded-corpus replay: 198/200 main, 30/30 safety; 10/20 fresh challenge replay. These are exposed questions and a changed corpus, not new independent validation. |
| Local code | 17 Python contract/server tests + scorer/worker smoke passed on complete corpus; mocks only |
| Real generation | 250 cases prepared, eligible subset only invokes writer; no real inference here |
| Live eval | Per-turn structural checks; optional separate judge; saving opt-in |
| Release authorization | Production, judge and candidate release validation pending |



## Runbook

Unzip application candidate into a new folder and open Start FinLens.command. It uses the original local venv, imports matching full reports without modifying originals, rebuilds vectors and opens a loopback browser address. Check actual model availability. Open Run model evaluation.command to measure real installed writer; import model-comparison.json in Fresh challenge.

Do not publish private excerpts, raw logs, passwords or model weights automatically. Before cloud release confirm source rights, provider terms, secret handling, retention and access isolation, budget/resource limits, error handling, UAT, deployment rollback and re-run benchmarks. Document first-run vs exposed replay separately.



## Next milestone

After final deployment, run the deferred 10–20-person pilot. Before claiming scale, collect independent numerical and faithfulness labels, pilot task completion and time reduction, judge calibration, and operational telemetry. A matching replay proves reproducibility, not judge accuracy.

Sources: product/benchmark/corpus-complete/; product/data/coverage.json; product/data/catalog.json; product/data/financial.json; product/benchmark/results.json; product/benchmark/replay.json; product/benchmark/fresh-first-run.json; V3_STATUS.md. Historical sources and exact artifacts are in this handover.
