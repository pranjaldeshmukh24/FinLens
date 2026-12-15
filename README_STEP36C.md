# Step 36C — Local grounded answer generation

Run in the existing FinLens project virtual environment. No prior files are modified.

1. `python -m pytest tests/ -q` (expected 510 total with the prior 498 baseline).
2. `python src/answer_local_query.py --local-use-confirmed download-model` (one-time public Qwen model download, ~1 GB; no source files read or transmitted).
3. `python src/answer_local_query.py --local-use-confirmed evaluate`
4. `open data/processed/extraction/mvp_evidence_approval_v1/local_answer_development_v1/`
5. `python src/answer_local_query.py --local-use-confirmed ask "What was HDFC Bank's consolidated interest earned for the quarter ended June 30, 2023?"`
6. `python src/answer_local_query.py --local-use-confirmed ask "According to Maruti's FY 2024-25 annual report, how many sales outlets and service touchpoints did it add?"`

The local model uses existing torch/transformers/huggingface_hub dependencies, CPU float32 (allow several GB of available RAM). The exact revision is 2b01de6d1108f9b2b5e46a726aa678a359b6c03b. Only specified files are downloaded; offline loading uses the same filter. Do not upgrade embedding dependencies unnecessarily: the earlier frozen runtime metadata must still match. Model files are fingerprinted for subsequent evaluation; these fingerprints are recorded, not independently signed. Python-level network guard and offline environment variables are used for inference, not an OS-level network sandbox.

The implementation loads the approved corpus, checks all original source hashes via the existing chain, verifies the frozen configuration, old holdout/replay digests, routing baseline and database. It routes questions, retrieves live from SQLite, applies the frozen similarity gate and source-span sufficiency rules. It does not read expected outcomes during answering. Exact financial records are rendered deterministically with scope/version and source metadata. A strict financial grammar limits extra requests. Unsupported/policy/ambiguous questions do not call the LLM.

For supported narrative questions, Qwen proposes a JSON list of verbatim source spans. The verifier accepts only the entire expected list of spans, with no additions or edits. Otherwise the system uses a deterministic extractive fallback. Attribution and citations are added by code, not the model. This intentionally does NOT test unrestricted paraphrasing or general semantic answerability. Exact extraction is redundant with the source-span checker but establishes a bounded local LLM integration and measures model compliance separately from fallback success. The model is not used as a judge. The rules are tailored to the pilot. The local model can be skipped entirely in a future deterministic production variant if it adds no value.

Evaluation runs 30 existing development questions with new live retrieval, not historical replay, and reports LLM exact acceptance and fallback separately. No fresh holdout, no independent labels, no cloud ingestion, no calculations. No score predictions. Model loading is excluded from reported per-case latency. The original V1 holdout files and V2 replay are preserved. Outputs are saved once; do not delete results just to rerun or tune. `ask` returns JSON with answer, source locator, decision and generation mode; it does not persist output. Evaluation writes `case_results.json`, `model_metadata.json`, `summary.json`. Share only summary and terminal output as previously agreed.

Tests use an in-memory-style temporary SQLite store and fake query embeddings / fake generator, not actual Qwen inference. Actual download, model inference, and the user's data lineage checks must be verified locally. This is a local self-reviewed research prototype, not an independently verified financial service.
