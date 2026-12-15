# FinLens — Step 30B.3: Bounded local evidence approval

Run from the FinLens project root with the existing virtual environment active.

1. Unzip the package into the project root.
2. Run `python -m pytest tests/ -q` (expected 396 passed if the existing baseline is 383).
3. Run the following only if the dashboard decisions genuinely reflect your source checks and you authorize the reviewed pilot records for local retrieval:

```bash
python src/build_bounded_approval_manifest.py --local-use-confirmed --approve-reviewed-pilot-for-local-retrieval
```

The script uses the dashboard review state, not the earlier CLI test. It checks the completed dashboard summary, exact packet digest, candidate and source hashes, and each record's explicit review confirmation. It rechecks all 75 source files through the existing packet loader. It stops on a mismatch, a missing confirmation, a changed source, or an existing approval output. It does not repair or overwrite review decisions. The project owner's explicit approval is required; the script cannot independently determine whether a human genuinely inspected the source.

Outputs (new directory):

`data/processed/extraction/mvp_evidence_approval_v1/bounded_local_approval_v1/`

- `approval_manifest.json`: local allowlist with source, candidate and decision provenance. Keep local.
- `summary.json`: counts and manifest digest; share this file for the next step.

Expected: 15 locally authorized records (5 quarterly, 5 annual, 5 narrative); 236 remaining eligible candidates excluded; 45 held candidates excluded. No generic ingestion, independent fact verification, calculations, cross-period comparisons, cross-company comparisons or cloud ingestion are authorized. This script writes permission metadata only; it does not create embeddings, index content, connect to a model or execute retrieval. Subsequent local indexing must consume and validate this manifest and keep the allowed modes and limitations intact.

No new dependencies. The 13 added test cases cover the approval logic with synthetic fixtures, including rejection of altered data and confirmations. The actual pilot packet was also reconstructed from the previously shared terminal output and its canonical digest matched the dashboard summary; an in-memory compatibility check used synthetic decisions, not real approval. The full local execution against your original source files and actual saved state remains to be run on your Mac.
