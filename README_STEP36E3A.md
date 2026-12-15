# Step 36E.3A — integrated reader candidate (shadow evaluation only)

The 36E.1 deterministic anchor planner recovered 10/10 financial plans. The 36E.2 Qwen sentence selector passed 6/10 positives and 2/3 negatives; it is not safe to serve as-is. This step compares a local, specialized extractive question-answering reader while integrating the anchor planner into a candidate answer pipeline. Existing serving scripts and outputs are not changed.

## Run from the FinLens root in the existing virtual environment

```sh
python -m pytest tests/ -q
python src/evaluate_reader_candidate.py --local-use-confirmed download-model
python src/evaluate_reader_candidate.py --local-use-confirmed evaluate
open data/processed/extraction/mvp_evidence_approval_v1/reader_candidate_experiment_v1/
```

Expected full project regression count: 562 (550 + 12), assuming no other local changes. Package-only tests use synthetic fixtures, not the user's full corpus. Actual QA model inference on the Mac has not been run by the package author.

Model: deepset/minilm-uncased-squad2, CC BY 4.0, revision `47059258066c6180ef824fb6076f7e2ef774f607`; model card https://huggingface.co/deepset/minilm-uncased-squad2. Download only model safetensors, configuration and tokenizer files (about 133 MB weights). Download command does not read financial files. Evaluation uses cached models, CPU, no generation calls, offline environment variables and existing Python network audit hook (not an OS sandbox). No new dependencies expected. The pinned revision and file hashes are recorded in output metadata. If download/load fails, preserve terminal error; do not upgrade dependencies or switch revisions without review.

## Design

Preserve existing successful baseline responses and policy outcomes. For clarifications, attempt explicit financial normalization using 36E.1 anchors plus additional exclusions for unsupported requests, then re-enter the existing strict financial lookup and provenance checks. This is a narrow rule-based fallback, not general intent understanding. For narrative insufficiency only, reuse the existing metadata/permission/threshold gate; run extractive QA on the question and approved passage. Compare the best start/end span logit sum with the CLS/CLS no-answer logit sum. Accept a strictly positive margin as an uncalibrated candidate, check offsets and basic numeric answer types, then return original containing sentence(s) with programmatic source citations. Reject oversize inputs rather than truncate. A positive margin, valid offset and accurate citation do not prove answerability; sentence expansion can include irrelevant context. Yes/no and multi-claim questions remain challenging. Narrative fallback repeats retrieval; latency includes this cost but excludes model loading.

## Output

`reader_candidate_experiment_v1/summary.json`, `case_results.json` (30 known challenge cases), `development_results.json` (30 development questions), `historical_results.json` (20 previously observed holdout questions), `model_metadata.json`. The historical holdout is a regression set now, not a blind test. All 80 questions are already known; no new independent labels. The runner verifies frozen source/data lineage, original challenge and financial/narrative experiment hashes, and refuses to overwrite results. The scorer sees labels only after answer generation; the reader sees only the raw question and source passage. It uses no LLM generation; reader calls are tracked separately. The prior scorer checks reference phrase inclusion/citations, not full semantic relevance or faithfulness.

Proposed regression gate: >=27/30 challenge passes, >=17/20 answerable passes, all 10 non-answer cases correct, zero unexpected answers, 30/30 development and 20/20 historical holdout passes. A pass is not approval for serving: independent reserved questions and user review still needed. If false accepts or missing answers remain, inspect per-case reader predictions and do not deploy the candidate. Keep all original results. No permissions expanded, no investment advice, calculations, cloud ingestion, or free-form answer generation.
