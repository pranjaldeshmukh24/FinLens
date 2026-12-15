# Step 36E.3B — Reserved reader evaluation

Purpose: freeze the already-tested integrated candidate, then evaluate 40 new questions on the existing 15 approved evidence records. The test is AI-authored with knowledge of the corpus and code; it is not independent or blinded gold. No serving changes, model downloads, threshold tuning, ingestion, calculations, external data transmission, or free-form generation.

From the FinLens root in the active virtual environment:

```sh
python -m pytest tests/ -q
python src/run_reserved_reader_eval.py --local-use-confirmed draft
open data/processed/extraction/mvp_evidence_approval_v1/reserved_reader_draft_v1/
```

Read `review_labels.md` against the approved pilot evidence before running the evaluation. The draft checks that required phrases occur in the corresponding approved chunks, binds the existing code hashes, and refuses duplicate questions from the prior datasets. Negative labels refer to the bounded pilot, not entire company filings. If a label is wrong, stop and report the case ID; do not attest. Do not edit the generated draft in place.

Only after actually reviewing all 40 labels:

```sh
python src/run_reserved_reader_eval.py --local-use-confirmed evaluate --owner-reviewed-all-40-labels
open data/processed/extraction/mvp_evidence_approval_v1/reserved_reader_results_v1/
```

The evaluation verifies prior result and model metadata hashes, the frozen code, source/database lineage, and the draft. It runs the unchanged reader candidate with raw question text only. It never uses expected answers to select evidence. Outputs are `case_results.json`, `summary.json` and `review_answers.md`. Preserve the first run; no overwriting. Review the actual answers for semantic relevance, completeness, misleading qualifiers and unsupported assumptions; the automatic phrase and citation checks do not prove faithfulness. The automatic gate is at least 36/40 overall, at least 17/20 answerable, all 20 non-answer outcomes correct, and zero unexpected answers. The joint criteria effectively require at least 37/40. A passing automatic gate is not release approval. Independent labels remain zero. No model is downloaded by this step.

Coverage: 10 financial paraphrases, 10 supported narrative questions, 10 narrative near-miss questions, 4 unavailable/wrong-year questions, 3 clarification questions and 3 restricted requests. 10 new unit tests; fixture-based tests do not establish live model performance.
