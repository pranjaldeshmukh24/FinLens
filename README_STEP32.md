# FinLens Step 32 — Local narrative embeddings

## Scope
This is the bounded 15-record pilot from Step 31, not a full-corpus index. Only the five authorized narrative passages are embedded; ten structured financial chunks remain in the exact lookup lane. The original source documents, approved chunks, and review files are not changed. No cloud ingestion, external inference, calculation permissions, or investment recommendations are enabled.

## Setup (macOS, from the FinLens root in the active .venv)
```bash
python -c 'import sentence_transformers, transformers, torch, numpy, huggingface_hub; print("Embedding dependencies available")'
```
If an import is missing, install `python -m pip install sentence-transformers` (network access required for installation). The project previously used local embeddings for synthetic fixtures, so dependencies may already be available.

### Download the public model separately, once
The following command requires internet access. It only requests public model files, never reads or sends the evidence. The exact model revision is pinned; only needed tokenizer/config/safetensors files are requested.
```bash
HF_HUB_DISABLE_TELEMETRY=1 python -c 'from huggingface_hub import snapshot_download; from src.build_local_embeddings import MODEL, REVISION, FILES; print(snapshot_download(repo_id=MODEL, revision=REVISION, allow_patterns=list(FILES)))'
```
The model is BAAI/bge-small-en-v1.5 (384 dimensions, 512-token input limit). See https://huggingface.co/BAAI/bge-small-en-v1.5. The safetensors weights are about 133 MB. No paid API or account is required for public model downloads under ordinary access conditions.

## Tests and execution
```bash
python -m pytest tests/ -q
python src/build_local_embeddings.py --local-use-confirmed
open data/processed/extraction/mvp_evidence_approval_v1/local_embeddings_v1/
```
The script reconstructs the approved snapshot, compares both chunk output files to it, and rechecks the 75 source files using earlier approval code. It requires the exact Step 31 canonical chunk digest. Model execution uses CPU and local-files-only loading with offline environment variables and a Python-level network audit guard (not an OS sandbox). It checks every input's token length including special tokens before encoding, and stops if any would be truncated. No retrieval scoring or database insertion happens yet. The document embedding input is the unchanged narrative text, with no instruction prefix; use the recorded query prefix for short-query retrieval in Step 33. It records model files' hashes, package versions, vector and source identities, and writes the outputs in a fresh directory, refusing to overwrite an existing run. Keep `embeddings.json` and `model_metadata.json` local; share `summary.json` and the test result.

Expected: five finite, unit-normalized, 384-dimensional vectors; no truncated passages; ten financial chunks not embedded; zero database writes; zero network calls in the embedding CLI. Actual token counts are measured during local execution. The number of tests is expected to be 418 if the preceding project suite had 406 tests.

## Testing limits
The 12 new tests use synthetic fixtures and a mock tokenizer/encoder. In the development environment, all 57 tests across Steps 30B.1 through 32 passed. Real model download and inference, and execution against the actual local financial files, have not been tested here. A successful local run is needed before proceeding to Step 33. No retrieval quality claim is made by this step.
