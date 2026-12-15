# FinLens Step 33 — Local retrieval store

Run from the FinLens project root with the existing virtual environment active.
Requires the successful Step 32 outputs and the offline snapshot loader patch from the preceding conversation. Do not reinstall the earlier unpatched embedding script. No new dependencies are needed.

```bash
python -m pytest tests/ -q
python src/local_retrieval.py --local-use-confirmed build
open data/processed/extraction/mvp_evidence_approval_v1/local_retrieval_v1/
```

Output: `evidence.sqlite3` (10 structured records and 5 narrative records with their 5 vectors), `summary.json`. The SQLite database retains the complete chunk and embedding payloads. The exact-lookup index uses typed metadata; narrative search scans only the company/year-filtered rows and computes cosine similarity with NumPy. This is a local vector store, not an ANN vector engine. No hosted database, network or new model downloads are used. The existing outputs are preserved. Build revalidates the upstream chunks, model metadata and embedding digests against the known Step 32 snapshot, and reads back the database. Queries reopen it read-only and revalidate the upstream snapshot, database hash and contents. Network prevention uses the existing Python audit hook and offline model flags, not an OS-level sandbox.

Test exact lookup:

```bash
python src/local_retrieval.py --local-use-confirmed financial --ticker HDFCBANK --metric interest_earned --period-end 2023-06-30 --duration-months 3 --basis consolidated --evidence-type quarterly
```

Expected `status: exact_match` and `value: 51168.14` (string, INR crore). The evidence remains as-reported and not independently audited.

Test a missing period (should abstain, not guess):

```bash
python src/local_retrieval.py --local-use-confirmed financial --ticker HDFCBANK --metric interest_earned --period-end 2025-06-30 --duration-months 3 --basis consolidated --evidence-type quarterly
```

Expected `status: insufficient_evidence`.

Test narrative retrieval:

```bash
python src/local_retrieval.py --local-use-confirmed narrative --ticker MARUTI --year 2024-25 --query 'How did Maruti expand its domestic distribution network?' --top-k 3
```

Expected `status: retrieval_candidates_only` and one Maruti narrative passage with cosine score. Actual query score is not predetermined. Model metadata and package versions must match Step 32; a mismatch fails closed. Optional `--scope` and `--reporting-version` narrow financial lookup. If multiple matches remain, the result abstains. A company filter is required for narrative retrieval; `--year` is optional. Only one narrative passage per company is available in this pilot, so retrieval coverage and relevance cannot be inferred from self-lookup tests. Narrative results are candidates, not an assertion that the question is answerable. No natural-language router, similarity threshold, LLM or answer generation is implemented yet. Comparisons, calculations, ingestion, and investment recommendations remain out of scope.

Share the generated summary and regression test count; keep the SQLite database local. New tests use synthetic fixtures and mocked embeddings, not the actual local reports or model.
