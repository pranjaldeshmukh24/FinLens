# FinLens Step 36B — Evidence sufficiency replay

This package adds a narrow, deterministic extractive commentary checker. It does not modify any previous script or frozen artifact. No new dependencies, model downloads, LLM calls, network calls or live retrieval queries are required.

From the FinLens root in the active virtual environment:

```bash
unzip -o ~/Downloads/FinLens_Step36B_Evidence_Sufficiency.zip -d .
python -m pytest tests/ -q
python src/check_evidence_sufficiency.py --local-use-confirmed --historical-replay-confirmed
open data/processed/extraction/mvp_evidence_approval_v1/evidence_sufficiency_replay_v1/
```

Expected regression count: 498 (484 prior + 14 new). The runner checks frozen dataset, source and database integrity, routing results, original development calibration and historical holdout results. It replays 12 development narrative cases and 8 historical holdout narrative cases using stored candidate IDs and scores and verified local chunk text. No re-embedding or retrieval. The original threshold (0.5669185113849664) and top-candidate rule are retained. The checker receives only question and candidate; reference labels enter only post-decision scoring. Returned spans are literal text with offsets and citation metadata. It fails closed for unsupported question forms, missing or ambiguous spans, metadata or permission mismatches and below-threshold scores. The result is `supported_by_pilot_rule`, not a proof of semantic entailment or a generated answer.

Outputs: `case_results.json` (local only; includes evidence spans) and `summary.json` (aggregate replay metrics). Output directory must not already exist. Preserve historical results; do not overwrite a run to improve its scores.

This grammar deliberately targets the ten supported narrative question types in the pilot. Both the development questions and previous holdout questions were visible during implementation; the latter are historical regression tests, not independent holdout data. Novel wording and unsupported intents may be rejected even when information exists. Regex matching is not semantic entailment and does not handle arbitrary negation, attribution, or context. The caller must pass validated chunks. The current pipeline has not evaluated generated answers, financial scope resolution, broad policy compliance or production performance. Use new, owner-reviewed reserved questions to evaluate the next version. No permission to transmit source data or expand retrieval scope is granted.
