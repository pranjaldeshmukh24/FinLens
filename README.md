# FinLens — complete-corpus research candidate

[Public project page](https://pranjaldeshmukh24.github.io/FinLens/) · [Evaluation Explorer](evaluation.html) · [Scripted design prototype](prototype.html)

This folder contains the actual expanded local research application source, numerical register, evaluation methodology, frozen reference questions and public derivatives of case-level results, as well as the updated product documents. The current project is presented at the repository root.

## Run locally from this public source checkout

Python 3.11+, Node 20+ and the exact 75 issuer PDFs are required to reconstruct the full report index. Use the source catalog under application/data/ to obtain and verify the exact originals; use Tesseract to reproduce OCR where possible. No model downloads or API calls are implicit.

```bash
cd application
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
python setup_assets.py
# Replace /path/to/reports with the local folder containing original PDFs.
# Optional OCR first (requires Tesseract):
python ocr.py /path/to/reports ocr-output
python ingest.py --from-root /path/to/reports --ocr-dir ocr-output
python train.py
python server.py --open
```

If not using OCR, omit --ocr-dir and the preceding command. A fresh extraction can differ from the historical snapshot (PDF extraction/OCR/software changes); do not claim exact replay parity until verified. The app needs the locally generated index. Do not commit it. The private complete handover contains the prebuilt index for the owner.

Run contract tests: `python -m unittest -q test_server test_generation` and `node benchmark/test_score.mjs`. Run a local replay into a new folder: `node benchmark/replay.mjs /tmp/finlens-replay-new`. The published reference scores are historical proxy results, not independent human accuracy.

The local writer is optional; use the documented cached model or installed Ollama model. Model output quality has not been validated. The Python server binds to loopback only; it is not a public multi-user server.

## Snapshot and publication boundary
75/75 report slots complete; 5,879/5,891 searchable pages; 25,902 chunks; 285 consolidated records. Main benchmark 198/200, numerical match 146/146, safety 30/30, narrative replay 10/20—all exposed cases. Actual generative inference and human calibration are pending.

Public source omits full report PDFs, verbatim narrative answer excerpts, screenshot packets, derived full-text index and vectors, live session data, environment credentials and model caches. These are retained privately where applicable. Public report availability does not establish unrestricted redistribution permission. The original private evaluation artifacts remain unchanged. The source-only checkout needs local report acquisition; it is not the full preindexed ZIP. The earlier private hosted extractive preview is not the current generative candidate.

The interactive prototype is scripted, not a live chatbot. See the deployment readiness document before any public cloud inference release.
