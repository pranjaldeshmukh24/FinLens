# Step 37B — Local judge experiment

Additive, owner-only evaluation. No serving changes, external APIs, or model downloads. Reuses pinned Qwen2.5-0.5B-Instruct from Step 36C. This is a feasibility test, not a validated judge or higher-level independent adjudicator.

From the FinLens root in the active venv:

```bash
python -m pytest tests/ -q
python src/evaluate_local_judge.py --local-use-confirmed
```

The first run uses 40 frozen reserved candidate responses (automatic reference/status/citation proxy labels, manual answer review still pending) and available logged baseline/candidate responses (owner reviews; unreviewed/uncertain labels excluded from agreement denominators). The same question can appear across groups, including smoke vs reserved, so do not pool these as independent observations. No new answer generation or reader inference is performed. The judge sees the question, proposed answer/status, and all 15 approved evidence records; it never receives the expected status, benchmark result, human verdict, review reason, model trace or pipeline ID. One fixed prompt, deterministic decoding, no tuning after seeing this run. The separate structural checker checks source identity and metadata, not semantic relevance; a structurally valid but misleading response can still pass a weak judge. Only exact PASS/FAIL/UNCERTAIN outputs are accepted; invalid responses count as uncertain in the hybrid. This is not a per-dimension scored rubric yet. Human agreement and failure detection are reported separately for smoke and owner sessions; automatic proxy agreement is separate again. No minimum release criterion is implied by these exploratory metrics.

Outputs: `data/processed/extraction/mvp_evidence_approval_v1/local_judge_experiment_v1/`. Share only `summary.json` or the terminal summary. `local_input_snapshot.json` and `results.json` can include raw local content and must stay local, along with the event database. Do not commit these files. The process uses offline environment flags, local-only model loading and a Python-level network guard (not an OS sandbox). First results are preserved; the command refuses to overwrite an existing output directory. If there is a runtime failure before output is written, fix the error and rerun. No claim of independent gold, production validation, or candidate release. Judge performance is not measured by the unit tests, which use mock generation. The original source documents and model weights are not bundled.
