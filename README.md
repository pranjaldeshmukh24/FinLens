# FinLens — latest source and case study

**V3.1:** [Project page](https://pranjaldeshmukh24.github.io/FinLens/v3/) · [Source and documents](v3/README.md) · [Aggregate evaluation overview](https://pranjaldeshmukh24.github.io/FinLens/v3/evaluation.html). The complete-corpus preindexed package and detailed evaluations remain with the project owner. The original bounded release is recoverable through [archive/v1-bounded-release](https://github.com/pranjaldeshmukh24/FinLens/tree/archive/v1-bounded-release).

---

# FinLens | AI evaluation harness & financial research assistant

**How do we know an AI system is ready to answer a user's question — and when should it refuse to answer?**

FinLens is an independent, hands-on AI Product Management project built with AI assistance. It uses publicly reported financial data to explore retrieval-augmented question answering, evidence sufficiency, deterministic financial calculations, and evaluation-driven release decisions. This repository contains the working local application, its evaluation code, frozen experiment artifacts, and the product prototype — not just a simulated chatbot.

[Open the Evaluation Explorer](https://pranjaldeshmukh24.github.io/FinLens/evaluation/) · [Explore the interactive design prototype](https://pranjaldeshmukh24.github.io/FinLens/prototype/) · [View the original consolidated evaluation dashboard](data/processed/extraction/mvp_evidence_approval_v1/consolidated_eval_dashboard_v1/20261215T091639881922Z/index.html) · [Local setup](#run-the-actual-application)

> Research MVP, not production validated. The prototype is scripted and uses fictional examples; the local application uses real reported financial evidence. The experimental reader and LLM judge were not approved for serving or automated release decisions. No investment advice or live market data.

## Why this project

Financial research requires finding the right company, metric, accounting basis and reporting period in long, heterogeneous reports. A plausible answer from the wrong table or an irrelevant but correctly cited passage can still be wrong. The goal was to build a traceable system and measure when it fails, rather than optimize for fluent responses.

The corpus covers HDFC Bank, Hindustan Unilever, Maruti Suzuki, Reliance Industries and TCS, across FY 2023–24 to FY 2025–26. The evidence proposal contains 296 candidates (251 eligible for review and 45 held); only 15 records were approved for bounded local retrieval. Four additional comparison pairs received separate local arithmetic authorization. Corpus size is not the same as answer coverage.

## Results and release decisions

| Evaluation | Result | Interpretation |
|---|---:|---|
| Software regression, publication workspace | 676/676 | 664 original tests + 12 supplemental synthetic demo tests; not answer accuracy |
| Frozen retrieval holdout | 14/16 | Two irrelevant narrative candidates accepted |
| Fresh baseline answer challenge | 14/30 | 16 unnecessary abstentions |
| Integrated reader regression | 80/80 | Previously known questions, not fresh validation |
| Reserved reader challenge | 35/40 | Four unexpected answers; candidate release blocked |
| LLM judge, reserved reference group | 35/40 agreement | All 5 labeled failures falsely approved; 0% failure detection |
| Final application challenge | 22/25 | Three supported question forms unnecessarily restricted; gate failed |
| Final challenge, answerable cases | 8/11 | 72.7% |
| Final challenge, non-answer cases | 14/14 | Zero unexpected answers in this set |
| Application diagnostics | 24/24 | 12 pair-routing + 12 single-lookup replay diagnostics |

Results are owner-reported local runs and preserved experimental snapshots, not independently validated production metrics. Datasets differ, may overlap, and must not be pooled into one accuracy score. Labels are code-aware AI-authored reference checks or owner reviews, not independent gold. The frozen judge experiment made 50 calls and accepted all seven labeled failures across its reference groups; these groups can overlap.

### What the evaluations changed

- **Retrieval:** A similarity threshold alone could not distinguish sufficiently relevant narrative passages from misleading near-misses. Added evidence sufficiency checks and explicit abstention.
- **Answer generation:** The small local generative model was unreliable for strict grounded extraction. Retained deterministic extraction for the serving baseline and evaluated a specialized reader separately.
- **Candidate evaluation:** The reader passed known regressions but failed on new questions over the same evidence. It remained shadow-only rather than being promoted.
- **Evaluator evaluation:** High agreement hid a judge that approved every response. Failure detection and false passes matter more than overall agreement.
- **Product design:** Initial UAT revealed that a single-company selection workflow missed the intended conversational research use case. Revised the prototype and implemented bounded comparisons, calculations and follow-ups.
- **Release:** Local demonstration is appropriate; production deployment is not supported by the evidence. Next priorities are independent semantic labels, broader validated coverage, query understanding and secure multi-user serving.

## Architecture

```mermaid
flowchart TD
  A[Public financial reports] --> B[Extract and normalize tables and passages]
  B --> C[Review evidence and preserve provenance]
  C --> D[Exact financial lookup]
  C --> E[Local embeddings and narrative retrieval]
  Q[User question] --> R[Query routing and evidence sufficiency]
  R --> D
  R --> E
  R --> F[Authorized comparison and Decimal arithmetic]
  D --> G[Grounded response or abstention]
  E --> G
  F --> G
  R --> H[Clarify or restrict]
  G --> I[Offline benchmarks and local shadow evaluation]
  I --> J[Candidate and judge experiments]
  J --> K[Release decision and dashboard]
```

The working application uses SQLite/NumPy, exact structured lookup, BAAI/bge-small-en-v1.5 (384-dimensional local embeddings), and deterministic calculations. The MiniLM extractive QA candidate is loaded for shadow evaluation, not promoted as a general answer generator. Qwen2.5-0.5B-Instruct was tested for grounded selection and automated judging. The current serving path is retrieval-grounded and primarily extractive/deterministic, not unrestricted LLM-generated financial answers.

## Explore the implementation

| Area | Entry points |
|---|---|
| Actual local application | [`src/finlens_research.py`](src/finlens_research.py) and [`src/finlens_research_assets/`](src/finlens_research_assets/) |
| Data extraction and review | [`src/extract_corpus_raw.py`](src/extract_corpus_raw.py), [`src/build_candidate_register.py`](src/build_candidate_register.py), [`src/build_bounded_approval_manifest.py`](src/build_bounded_approval_manifest.py) |
| Chunking, embeddings, retrieval | [`src/build_local_chunks.py`](src/build_local_chunks.py), [`src/build_local_embeddings.py`](src/build_local_embeddings.py), [`src/local_retrieval.py`](src/local_retrieval.py) |
| Query understanding and grounding | [`src/route_local_query.py`](src/route_local_query.py), [`src/check_evidence_sufficiency.py`](src/check_evidence_sufficiency.py), [`src/answer_local_extractive.py`](src/answer_local_extractive.py) |
| Financial arithmetic | [`src/compare_financial_pairs.py`](src/compare_financial_pairs.py) |
| Offline evaluation | [`src/build_golden_eval_dataset.py`](src/build_golden_eval_dataset.py), [`src/run_offline_eval.py`](src/run_offline_eval.py), [`src/freeze_eval_config.py`](src/freeze_eval_config.py), [`src/run_holdout_eval.py`](src/run_holdout_eval.py) |
| Candidate experiments | [`src/evaluate_reader_candidate.py`](src/evaluate_reader_candidate.py), [`src/run_reserved_reader_eval.py`](src/run_reserved_reader_eval.py) |
| Online shadow evaluation | [`src/online_eval_shadow.py`](src/online_eval_shadow.py), [review workflow](README_STEP37A.md) |
| Evaluating the evaluator | [`src/evaluate_local_judge.py`](src/evaluate_local_judge.py), [judge methodology](README_STEP37B.md) |
| Final challenge | [`src/evaluate_research_release.py`](src/evaluate_research_release.py), [evaluation method](README_STEP38B5.md) |
| Preserved outputs | [`data/processed/extraction/mvp_evidence_approval_v1/`](data/processed/extraction/mvp_evidence_approval_v1/) |
| Software tests | [`tests/`](tests/) |

The `README_STEP*.md` documents preserve development history, including original local-only controls and superseded experiments. `prototype/` and `technical_demo/` are supplementary synthetic demonstrations, not the actual application.

## Run the actual application

### 1. Set up Python

The recorded environment is macOS with Python 3.12.16 and CPU inference. Other platforms have not been verified. GitHub Pages serves the design prototype only; it cannot execute this Python backend.

```bash
git clone https://github.com/pranjaldeshmukh24/FinLens.git
cd FinLens
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r docs/runtime-environment.txt
```

The recorded environment is a snapshot, not a cross-platform lockfile. The earlier `requirements.txt` and `requirements-lock.txt` are historical; exact model package versions are in `docs/runtime-model-versions.txt`. If package installation or hash checks fail, report the issue rather than bypassing integrity checks or silently upgrading the model.

### 2. Restore the exact source reports

Original PDFs and workbooks are not bundled by default. The runtime verifies all 75 source file hashes. See [`docs/runtime-source-manifest.csv`](docs/runtime-source-manifest.csv) for exact expected relative paths and SHA-256 values, and [`docs/runtime-source-catalog.csv`](docs/runtime-source-catalog.csv) for official archive URLs and available direct-link candidates. Use the original acquisition scripts in `src/` and the acquisition notes in `docs/` to obtain the reports, respecting publisher terms. Some reports require manual download; a different version of a report may not match the recorded hash.

Save the files at the listed paths or, if you already have the exact corpus in another FinLens project folder, restore it using:

```bash
python scripts/verify_source_reports.py --from-root /path/to/existing/FinLens
python scripts/verify_source_reports.py
```

The helper validates exact bytes before copying and never overwrites a different file. It does not download, alter or redistribute reports. Acquisition from the public websites has not been independently replayed from a clean machine; the required hashes are preserved so mismatches are visible.

### 3. Download the two pinned public runtime models

These commands download public model files only, not financial data. The application itself subsequently uses local cached model files.

```bash
HF_HUB_DISABLE_TELEMETRY=1 python -c 'from huggingface_hub import snapshot_download; from src.build_local_embeddings import MODEL, REVISION, FILES; print(snapshot_download(repo_id=MODEL, revision=REVISION, allow_patterns=list(FILES)))'
python src/evaluate_reader_candidate.py --local-use-confirmed download-model
```

Models: [BGE small](https://huggingface.co/BAAI/bge-small-en-v1.5) and [MiniLM QA](https://huggingface.co/deepset/minilm-uncased-squad2). Model code records exact revisions and checks hashes and package versions. The experimental Qwen model is not needed for the main application; see `README_STEP36C.md` for its setup.

### 4. Verify and start

```bash
python -m pytest tests/ -q
python src/finlens_research.py --local-use-confirmed --check
python src/finlens_research.py --local-use-confirmed --log-local-content
```

Manually type `http://127.0.0.1:8765/` into a browser. The app binds to localhost and explicitly opts into raw local logging; do not enter secrets or personal information. Stop with Ctrl+C. There is no public backend or multi-user authorization.

Try these supported questions:

- Compare TCS and Reliance consolidated total assets as of March 31, 2024?
- What is the absolute difference? (Immediately after the comparison.)
- Calculate TCS consolidated reported YoY revenue growth from FY24 to FY25?
- Compare HDFC Bank and ICICI Bank consolidated assets for FY25? (Expected restriction.)

The current MVP supports only approved evidence and four authorized pairs. Source locators and scope qualifications are displayed. It does not support arbitrary financial computations.

## Run evaluations

```bash
# Final application challenge: original outcome was 22/25, not a passing release gate.
python src/evaluate_research_release.py --local-use-confirmed

# Generate new local shadow events for inspection and manual review.
python src/online_eval_shadow.py --local-use-confirmed smoke --log-local-content
python src/online_eval_shadow.py --local-use-confirmed summary
```

The final challenge writes a new timestamped result; exit status 2 means the quality gate did not pass, while exit status 1 indicates an execution problem. The original run is preserved. Earlier experiment runners generally refuse to overwrite frozen outputs; consult their step-specific README before rerunning. Preserve a separate working copy for new experiments.

The repository includes the reviewed, byte-preserved frozen judge input and result JSON files, plus historical shadow and research session JSON exports. The Evaluation Explorer reads these recorded artifacts; it does not call models or invent outputs. Original event SQLite databases remain local; the exported JSON uses session aliases and is a derivative, not an identical database copy. The original judge runner and aggregate dashboard rebuild use those databases; exact historical model replay from the frozen JSON alone still requires a separate replay runner and verification. The existing frozen output directories are not overwritten. New shadow sessions can be generated locally. See `docs/evaluation-explorer.md` for the explorer workflow and metric definitions.

## Data, privacy and limitations

Publicly available filings are not necessarily licensed for unrestricted redistribution. Source URLs and checksums identify the original reports; third-party documents and model weights retain their original rights and licenses. No credentials, original session databases or model caches are intended for publication. The owner reviewed and approved the frozen judge records and session JSON exports for publication; source documents and third-party material remain subject to their original rights. The application is an educational research MVP, not investment advice. It is not designed for unattended public serving, and its offline checks do not replace independent semantic validation.
