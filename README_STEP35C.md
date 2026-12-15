# FinLens Step 35C — Frozen holdout evaluation

Run from the FinLens project root in the existing virtual environment, after successful Step 35B. This package adds files only; do not modify any frozen source files or evaluation data. No new dependencies.

```bash
python -m pytest tests/ -q
python src/run_holdout_eval.py --local-use-confirmed --frozen-holdout-confirmed
open data/processed/extraction/mvp_evidence_approval_v1/offline_eval_holdout_v1/
```

Expected regression baseline: 472 tests (462 + 10). Five existing SWIG warnings may remain.

The script validates the specific freeze digest, the recorded code hashes, original data and model lineage, saved development results and calibration, approved source hashes, and the reserved case IDs. It recomputes development calibration only from previously stored development scores as an integrity check, without executing development queries. It runs only the HINDUNILVR and RELIANCE holdout cases, using the existing retrieval functions, top-k 3 and exact frozen threshold 0.5669185113849664. The database is opened read-only. Network operations are blocked by the same audit hook used previously; the model is loaded from the local cache.

Of 20 reserved cases, 16 execute retrieval (8 financial and 8 narrative). Two policy and two clarification cases remain explicitly not evaluated. No LLM is used. It records actual scores, lookup outcomes, candidate-gate failures, ranking metrics and latency, including failed cases. A completed run does not imply all checks passed. It does not tune the threshold or overwrite existing outputs. If the run reports STOP, preserve the original frozen files and report the error; do not change hashes or delete an earlier evaluation.

Outputs: `case_results.json` and `summary.json` in `offline_eval_holdout_v1/`. Share the summary and regression test result. Case results can remain local unless needed to investigate failure.

Limitations: 15 approved pilot records, one narrative passage per company, reference labels owner-attested but not independent, holdout labels visible during authorship, oracle retrieval lane and metadata, no answer generation or policy routing tested. Candidate similarity acceptance is not evidence entailment or end-to-end accuracy. Do not tune against these holdout outcomes; use development data or a new independently reserved test set for future iterations.
