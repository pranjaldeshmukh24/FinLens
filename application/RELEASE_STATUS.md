# FinLens Research — local generative candidate

This is an incremental upgrade to the private 2.1 release, not a validated public production release. The historical results remain immutable.

## Open
1. Unzip into a new folder, leaving the original FinLens project untouched.
2. Double-click **Start FinLens.command**. It finds the original venv, verifies and imports the original PDFs, and re-fits retrieval vectors if scikit-learn is installed. It enables your previously cached Qwen model for generative synthesis, if the dependencies and weights are present.
3. Use the same chatbot URL printed by the launcher. In Evaluations, the Fresh challenge tab shows the latest 20 evidence-backed challenge cases. Turn on saving if you want history retained.

The writer only runs for narrative answers with retrieved evidence. It produces new prose and per-claim source pointers. Exact supporting quotes, numeric literal matching, source IDs, lexical overlap and instruction/advice checks limit some classes of error, but do **not** verify semantic entailment. The original extract is retained. Invalid output falls back to source excerpts. Financial calculations continue to use the deterministic financial register and formulas. The model is not allowed to replace them. Incomplete or unsupported evidence still causes a clarification or abstention. No model is guaranteed to answer all questions.

## Run the actual model comparison
Double-click **Run model evaluation.command**. It evaluates 250 cases (200 historical main + 30 safety + 20 fresh) on the active local corpus. For eligible answers it invokes the writer and compares automatic answer/concept/location checks to the original baseline, capturing model latency, tokens, attempted calls, fallbacks, regressions and improvements. The result is written to a new dated directory beneath ~/.finlens/generation. Load the generated model-comparison.json into the Fresh challenge tab. The original comparison records are not overwritten.

The benchmark can be run with a stronger locally installed model by setting FINLENS_WRITER to an exact local Ollama model tag. To run online judge evaluations, set FINLENS_JUDGE to a different installed local model. The app will then attempt a review after each chat answer, whether or not saving is enabled. When enabled, saving also stores the review; otherwise results are only in the tab. This version never accepts the same model for writer and judge. Automatic review is advisory; human labels are needed to measure agreement and missed-failure recall. For a judge-only launch use Start with local judge.command.

## Verification on the development host
- Complete corpus: 75/75 full PDFs, 5,879 of 5,891 searchable pages, 25,902 passages. All six previously partial documents matched the exact source hashes.
- Complete-corpus replay: 198/200 main, 30/30 safety, 146/146 numerical reference matches and 10/20 narrative replay. F001 (HDFC FY24 branch presence) regressed from the TCS-expanded snapshot (11/20). These are exposed questions. See benchmark/corpus-complete/.
- Prior regression: 198/200 main and 30/30 safety, **exposed questions**.
- New first-run challenge: 11/20 strict concept + citation matches, nine failures. Source-authored AI labels, not independent human labels. This is a harder set of narrative questions, not a like-for-like score comparison to the mostly numerical prior benchmark.
- 17 Python server/model-contract tests, scorer self-tests, worker/snapshot integration smoke: pass. Model tests use mock completions.
- 250 model-comparison inputs constructed; 34 current responses eligible for synthesis. **No real model inference was run here.** The model weights or an inference endpoint are unavailable in this environment. No promise of model quality or latency until measured on the Mac or another inference host.

## Remaining release gates
- All 75 full originals are now indexed. Twelve pages had insufficient searchable text; full PDF coverage does not establish complete factual or numerical coverage.
- Index coverage is not the same as every table cell extracted accurately. The deterministic financial register covers 285 records, not all line items.
- Run actual model comparison, independently review new cases, broaden financial table coverage and narrative retrieval, calibrate a separate judge, and, after final deployment, run the real 10–20 user pilot. No user outcome data exists yet.
- The private hosted version has no generative endpoint. Keep it labeled extractive until a legitimate model-serving integration is available. Public GitHub and portfolio deployment remain separate from this local candidate.
