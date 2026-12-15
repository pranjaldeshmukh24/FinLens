# Step 36D — Fresh end-to-end challenge evaluation

Purpose: measure the unchanged V2 extractive pipeline on 30 new questions against the same 15 approved evidence records. Ten financial paraphrases, five narrative paraphrases, five new narrative intents, five unavailable questions, three restricted requests and two clarification cases. These are code-aware, AI-authored challenge labels, not a blinded or independent gold benchmark. No tuning on this set. A correct abstention on an unavailable question is a pass; an unnecessary abstention on an answerable question is a failure.

From the FinLens project root, with the existing virtual environment active:

```bash
unzip -o ~/Downloads/FinLens_Step36D_Fresh_Answer_Eval.zip -d .
python -m pytest tests/ -q
python src/run_fresh_answer_eval.py --local-use-confirmed draft
open data/processed/extraction/mvp_evidence_approval_v1/fresh_answer_eval_draft_v1/
```

Expected full test count: 530 assuming the previous 520-test baseline. Review `review_labels.md` against the approved evidence. Draft checks the previous lineage, reference values and required phrases, and records the local source-code hashes. No retrieval scoring or generation-model calls in the draft. Do not run evaluation if the reference labels are wrong; version the challenge instead of editing the frozen files.

After personally reviewing and accepting all 30 labels:

```bash
python src/run_fresh_answer_eval.py --local-use-confirmed evaluate --owner-reviewed-all-30-labels
open data/processed/extraction/mvp_evidence_approval_v1/fresh_answer_eval_results_v1/
```

The evaluator checks the unchanged draft, review document, code and earlier V2 baseline; it uses only the question at inference time. It records status, lane, all required reference phrases (both in supporting spans and the final text), financial values/units, exact citation and chunk ID, unexpected answers, unnecessary abstentions and per-case latency. Required-phrase matching is a narrow automated check, not a comprehensive semantic faithfulness judge. The results preserve original frozen evaluation outputs. The run is local, with network blocked, no generation model loaded or called. It does not expand evidence approval or enable calculations, investment advice or cloud ingestion.

The draft and result folders are write-once in normal use. Preserve failed cases and do not adjust the original threshold to improve this set. The test corpus is unchanged and question authors have seen past results and code. Use separately authored questions and more diverse evidence for a later independent evaluation.

Tests in this package use synthetic fixtures and mocked query embeddings; the actual evidence, embedding scores and full regression suite must be evaluated on the user's Mac. Expected challenge pass count is deliberately unspecified.
