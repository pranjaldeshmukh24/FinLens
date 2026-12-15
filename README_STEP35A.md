# FinLens Step 35A — Draft development retrieval evaluation

Purpose: run a diagnostic against the existing 50-case draft dataset. The 30 development cases contain 24 retrieval cases (12 financial, 12 narrative) and six routing/policy cases not yet evaluated. No holdout query is executed, no reference labels are modified, and no answer generation is scored. No external API or network access is allowed during execution. This does not grant any additional evidence permissions.

From the FinLens project root, with the same virtual environment and the Step 32 model snapshot fix already applied:

```bash
unzip -o ~/Downloads/FinLens_Step35A_Offline_Development_Eval.zip -d .
python -m pytest tests/ -q
python src/run_offline_eval.py --local-use-confirmed --draft-development-confirmed
open data/processed/extraction/mvp_evidence_approval_v1/offline_eval_development_v1/
```

Expected regression total: 454 (442 existing + 12 new). No additional dependencies. This package was tested using synthetic fixtures, a local SQLite database and mocked query vectors; actual local model inference and original corpus integrity must be confirmed by the user's run.

The second confirmation flag acknowledges that these are draft reference labels and results are exploratory. It is not owner sign-off. The runner validates the dataset digest, prior artifacts, source hashes and model/runtime configuration. If data has changed it stops. It will not overwrite a completed evaluation output.

Outputs: `summary.json` (counts, metrics, timing and lineage), `case_results.json` (per-case retrieval outcomes, IDs and scores), `calibration.json` (development threshold trials and selected provisional threshold). Share the summary and regression test result; leave the case-level results and configuration local unless needed for debugging.

Metrics: financial lookup correctness (ID/value/unit/source), raw narrative Recall@1/3, Precision@1/3 (fixed K denominator, even when fewer candidates are returned), MRR@3, wrong-year exclusion, off-topic candidate return, candidate gate metrics, and p50/p95 latency (excludes model loading, includes query encoding for narrative). Ranking metrics use answerable narrative cases only. The development threshold is selected to minimize incorrect acceptance first, maximize relevant acceptance second, and prefer a higher threshold on ties. An all-reject threshold is possible. The gate is diagnostic only and does not establish semantic answerability or modify the retrieval API. With one passage per company and templated negatives, rankings and calibration are not representative of a larger corpus.

Before a holdout run: owner review the reference labels, resolve the identified limitations or document acceptance, freeze the dataset and calibration config, and run a separately implemented holdout evaluation without retuning. No automatic question routing, policy compliance, or LLM generation evaluation is claimed here.
