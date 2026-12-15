# FinLens Step 31 — Local evidence chunking

Run from the FinLens project root with the existing virtual environment active.
Requires Steps 30B.1, 30B.2, 30B.2.1 and 30B.3 installed and the approved local snapshot matching the Step 30B.3 summary shared on December 12, 2026. No new dependencies.

```bash
python -m pytest tests/ -q
python src/build_local_chunks.py --local-use-confirmed
open data/processed/extraction/mvp_evidence_approval_v1/local_chunks_v1/
```

Expected: 15 chunks, 10 structured financial records and 5 intact narrative passages. Financial values are strings with original units and normalized values; the exact-lookup key retains metric, ticker, period, basis, scope and reporting version. Narrative text is retained verbatim, including whitespace, with source locator, passage hash and attribution. No arbitrary fixed-size splitting or overlap is applied to this bounded corpus. Long-passage tokenization and indexing are later steps. No embeddings or network calls are made. No calculations, verified-fact promotion, cloud ingestion, or new approvals are enabled.

The script revalidates the original source hashes, saved dashboard state, candidate hashes, and the reconstructed authorization, then pins the manifest to the previously shared digest. It fails closed if any of these change. It creates a new directory atomically and refuses to overwrite an existing chunk run. Existing source and review files are not changed (the existing review lock is used for synchronization).

Outputs: `chunks.json` (keep local), `summary.json` (share for review). Send the summary and regression test output. If a STOP message appears, share it without altering the approval snapshot.

Testing: 10 new synthetic fixture tests; 45 combined tests across the five incremental packages. A separate local compatibility check on the reconstructed pilot packet matched the packet digest and produced 15 chunks using simulated review decisions; this is not a test of the actual saved approval or source files on your Mac.
