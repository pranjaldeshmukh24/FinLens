# Step 36C.2 — Extractive serving baseline

The six real Qwen outputs in Step 36C were all fenced JSON; four also changed the required exact spans. V1 returned the same deterministic fallback text in all six narrative answers. This additive package removes redundant generation inference from the default pilot serving path. It preserves the original implementation, model files, evaluation outputs, frozen configuration, and threshold. The adapter passes the already validated spans through the existing V1 validation and rendering code using local JSON serialization, not LLM inference. Its returned metadata explicitly records `llm_called: false` and `generation_mode: deterministic_extractive` for supported narratives. BGE query embeddings still run locally. No new dependencies or downloads.

From the FinLens root in the active virtual environment:

```bash
unzip -o ~/Downloads/FinLens_Step36C2_Extractive_Baseline.zip -d .
python -m pytest tests/ -q
python src/answer_local_extractive.py --local-use-confirmed evaluate
python src/answer_local_extractive.py --local-use-confirmed ask "According to Maruti's FY 2024-25 annual report, how many sales outlets and service touchpoints did it add?"
open data/processed/extraction/mvp_evidence_approval_v1/local_answer_extractive_v2/
```

Expected regression count: 520 if the previous baseline was 510. Expected development targets: 30/30 passes and 30/30 identical answers/evidence compared with V1, zero LLM calls and six deterministic extractive narrative answers. Results and latency must be measured locally; no fresh holdout or production validation is claimed. Equivalence compares all answer-result fields except the two generation-mode markers. The latency comparison uses saved V1 and current V2 per-case timings and excludes model loading; it is not a controlled repeated benchmark. The existing model remains available through the original answer_local_query.py command. No free-form answer generation is implemented here. Future generative experiments should demonstrate additional value on fresh questions rather than merely copying already extracted text.

Output: `case_results.json`, `summary.json` in `local_answer_extractive_v2/`. The command refuses to overwrite an existing output directory and checks previously frozen lineage, baseline results, generator metadata and V1 answer code. The original source documents and baseline outputs must remain locally available. Share summary and terminal output only.

Package tests were run using available prior packages and synthetic fixtures/mocked embeddings, not the user's real financial documents or Mac runtime. Existing narrow query grammar, owner-attested labels, restricted calculation and ingestion permissions, and source-as-reported caveats remain unchanged.
