# FinLens — Master project checklist

Snapshot: 10 December 2026 | Current step: 29D.4 (Maruti mapping)

Status: [x] confirmed complete for stated scope; [ ] open. Open items marked **Current**, **Deferred**, **Unverified**, or **Pending**. Pilot completion is not full-corpus completion. Do not mark an item complete without evidence (log, artifact, test or review). Keep a record of dates and evidence as items close.

## 1. Product discovery and planning
- [x] Define product problem, MVP scope, five companies, three fiscal years (FY2023–24 to FY2025–26), no investment advice, zero paid infrastructure target.
- [x] Draft PRD, product strategy, discovery plan, corpus audit and technical architecture.
- [ ] **Deferred:** Conduct customer interviews, validate personas/JTBD, pain points, alternatives and willingness to use; update assumptions and prioritization.
- [ ] **Deferred:** Competitive/product comparison and willingness-to-pay research if relevant; no pricing validation claimed.
- [ ] **Pending:** Review PRD acceptance criteria, metrics, journey/wireframes, edge cases, tracking, dependencies and related documents against implemented product; update scope, risks and decisions.

## 2. Infrastructure
- [x] Python, pip, Homebrew, VS Code, virtual environment, project folders, libraries and initial Git commit.
- [x] Supabase read connection; Groq generation and judge connection (user confirmed); local BGE embedding test (384 dimensions, 512-token limit).
- [ ] **Unverified:** Verify GitHub private repo push, remote and clean status; confirm .env, raw/processed data and private reference/eval files are excluded; ensure no secrets in history.
- [ ] **Unverified:** Verify actual database schema, pgvector extension, grants/RLS, write and vector query tests; verify anonymous access is denied.
- [ ] **Deferred:** Confirm current free quotas, storage limits, model availability, hosting, retention/privacy and projected costs before cloud use. No paid upgrade without approval.
- [ ] **Pending:** Update .env.example (placeholders only), dependency lock, reproducible setup and README; commit code and safe experiment docs.

## 3. Source collection and permissions (Step 21)
- [x] Initial corpus inventory and 10-report sample download; Reliance two PDFs manually recovered; all 10 subsequently processed.
- [ ] **Deferred / release blocker:** Verify official source identity, periods, completeness and provenance for each report; record Reliance manual-download provenance.
- [ ] **Deferred / release blocker:** Review and record terms/permissions for local processing, storage, embeddings, external LLM processing, redistribution/public deployment; resolve licensing/regulatory questions and obtain legal review where necessary. Public availability is not permission. Keep restricted or unresolved content out of cloud/public systems.
- [ ] **Deferred:** Resolve unverified archive links and collect remaining 65 essential report entries (15 annual + 60 quarterly total), prefer official Excel/structured formats where available, validate fingerprints, duplicates and versions. Maintain inventory and failure log.
- [ ] **Deferred:** Corpus audit remaining pages, formats and sizes; address HDFC merger comparability, Reliance currency/unit distinctions, HUL structured files; confirm DB size estimate before bulk ingestion.
- [ ] **Post-P0:** Reassess 60 investor presentations and 60 earnings transcripts (P1; not required for initial prototype); rights, availability and extraction review before inclusion.

## 4. Extraction and validation (Steps 22–23)
- [x] Baseline first-five-page extraction on 10 reports (50 pages); flag analysis.
- [x] V1 failure analysis, V2 TCS pilot, V3 TCS/HUL pilot, V4 five-company execution; Maruti intentionally quarantined.
- [x] Exploratory V4 benchmark: 20/24 rows (83.3%), 104/108 cells (96.3%); 89 local sample-verified facts from passing rows; below extraction quality targets. Not held-out or corpus-wide.
- [x] Local validation input confirmed by successful Step 24 loader: 89 sample-verified facts, 20 source rows, 4 companies (terminal output, 8 Dec).
- [ ] **Unverified:** Independently reproduce/review full Step 23 benchmark on Mac and retain benchmark outputs privately; Step 24 input check does not verify the benchmark scores.
- [ ] **Deferred:** Resolve Maruti corrupted text via cleaner official structured source/PDF or carefully verified manual extraction; do not guess characters.
- [ ] **Deferred:** Generalize calibrated layouts across years and filings; handle scanned/image pages, fragmented digits, invalid characters, wrapped labels and duplicates, multi-page tables, headers, footnotes and narrative text.
- [ ] **Deferred:** Preserve nested hierarchy, exact metric semantics, quarterly vs annual vs point-in-time periods, currency, units (crore/million/per-share/%), standalone vs consolidated and comparability context; verify signed/blank/dash values.
- [ ] **Deferred:** Measure table detection precision/recall (proposed ≥95%), numeric and row association accuracy (≥99%), metadata completeness (100%) and extraction latency on representative/held-out reports. Review both flagged and unflagged data; require source-verified approved evidence for ingestion.
- [ ] **Deferred:** Full extraction and cleaning of 75 reports; validate facts, narrative and citations; remove duplicates across table/text and overlapping filings; quarantine unresolved errors; record coverage and evidence approval. Never treat missing data as zero.

## 5. Chunking and embeddings (Steps 24–25)
- [x] Define fixed-size (roughly 510 content tokens/51 overlap) and financial row-aware strategies; prepare script and structural tests.
- [x] Execute both chunking strategies on Mac with actual BGE tokenizer; 8 fixed chunks (8 partial-fact chunks, max 512 tokens), 20 row-aware chunks (0 partial-fact chunks, max 210 tokens); 89/89 complete facts in each variant. Evidence: terminal output, 8 Dec.
- [x] Run Step 24 and 25 unit tests on Mac: 6/6 passed in 0.10 s (8 Dec).
- [ ] **Unverified:** Independently inspect actual chunk/embedding JSON and source references; preserve both variants. Retrieval accuracy remains unmeasured.
- [x] Generate both local embedding variants on Mac: 8 × 384 and 20 × 384, unit norms reported, token/shape checks passed; 0.7139 s and 0.4291 s single-run encoding times (8 Dec).
- [ ] **Deferred / maintenance:** Replace deprecated get_sentence_embedding_dimension call with compatible new API and rerun tests; benchmark latency with repeated warm/cold runs.
- [x] Run local retrieval first: Step 26 smoke tests and 4/4 unit tests passed on Mac (8 Dec).
- [ ] **Deferred / release blocker:** Use synthetic data for Supabase/Groq cloud tests until rights/privacy reviewed. Load only permitted evidence into cloud, validate inserts and retrieval/cosine, filters, indexing and deduplication.
- [ ] **Deferred:** Repeat validated chunking/embedding pipeline on expanded approved corpus, including narrative, full financial tables, and footnotes.

## 6. Baseline RAG application
- [x] Step 26 local retrieval baseline (top-K 5, explicit ticker filter, trace generation); TCS revenue rank 1 both variants filtered/unfiltered; Maruti 0 results; TCS emissions returned irrelevant results; 4/4 retrieval unit tests passed on Mac.
- [ ] **Unverified:** Independently inspect actual retrieval traces; measure labeled fact-level ranking, recall and latency; no general retrieval accuracy claim.
- [x] Step 27A local deterministic evidence gate and cited template answer; Mac 19/19 combined tests (0.12 s), 8/8 expected scenario outcomes across both variants (4 answers and 4 abstentions), correct citation in answerable cases; development smoke tests only (8 Dec).
- [ ] **Unverified:** Independently inspect Step 27A answer trace JSON and retain evidence privately.
- [x] Step 27B synthetic-only pilot script and 10 new unit tests prepared; 29/29 combined tests passed in authoring environment using simulated embeddings/mock API.
- [x] Step 27B Mac dry/live execution: 29/29 unit tests; 7/7 scenarios in each run, 2/2 live LLM responses accepted and five cases skipped the API (8 Dec, user terminal output).
- [ ] **Unverified:** Independently inspect Step 27B traces for usage, latency, failures and provider billing/quota; retain synthetic-only boundary. Broader safety and generation validation remain open.
- [x] Step 27C deterministic Decimal calculation script and 15 new tests prepared; 44/44 combined tests passed in authoring environment (mock/synthetic tests).
- [x] Step 27C Mac execution: 44/44 tests in 0.16 s; 10/10 expected outcomes across both variants: YoY 9.65%, QoQ 5.38%, difference INR 6,219 crore, ratio 19.50%, missing operand abstention (8 Dec, user terminal output).
- [ ] **Unverified:** Independently inspect calculation trace JSON and source references; verify more cases with fresh operand-specific retrieval.
- [ ] **Pending:** Integrate calculation engine with natural-language routing, per-operand retrieval, broader comparability/units policies and generation validation; benchmark on independent examples.
- [ ] **Pending:** Broader generation and validation beyond two permitted sentences; real financial evidence blocked until source permissions and privacy resolved.
- [ ] **Pending:** Broaden question parsing, metric aliases, explicit reporting basis, date/period handling, arithmetic, comparison and clarification; test against independent cases.
- [ ] **Pending:** Integrate generation model with grounded prompts; deterministic Python calculations, period/currency/unit checks, missing/conflicting data handling, no unsupported forecasts or buy/sell/hold/advice.
- [ ] **Pending:** Test cited answers, abstentions, follow-up queries and edge cases; separate extraction, retrieval and generation failures; prevent prompt injection and untrusted document instructions.
- [ ] **Pending:** Track query traces, retrieved IDs/scores, model/prompt versions, latency, token usage, error states; avoid sensitive logs; synthetic cloud tests until permission cleared.

## 7. Offline evaluation harness
- [x] Step 28A reusable local pipeline script: 10 new tests using simulated vectors; 54/54 total passed in authoring environment.
- [x] Execute unified pipeline on Mac with cached actual BGE model; verify lookup, calculation with independent operand retrieval, missing metric/company, unsupported requests; trace contents still pending independent inspection. 54 tests and five smoke scenarios passed.
- [ ] **Pending:** Define initial development suite and separate held-out cases; measure per-operand retrieval and union evidence budget for calculations.
- [ ] **Pending:** Design and validate 200 golden QA examples + 30 dedicated safety cases, covering all five companies, periods, metrics, arithmetic, comparisons, narratives, missing data and adversarial prompts; distinguish synthetic vs real.
- [ ] **Pending:** Record source/page/fact IDs, expected answers, tolerances, categories and difficulty; deduplicate, create development and sealed holdout sets; independent human checks where possible.
- [ ] **Pending:** Implement deterministic numeric/citation/safety checks and retrieval Recall@K, MRR, generation correctness, faithfulness, abstention, latency, cost; save versioned run results and regression cases.
- [ ] **Pending:** Calibrate GPT-OSS-120B judge against human labels; rubric, agreement, bias, judge failures, higher-level adjudication as needed; verify quotas and data processing permissions.
- [ ] **Pending:** Controlled experiments: chunking strategy, size, overlap, embedding alternatives, top-K, metadata filters, hybrid search, reranking, prompts and generator choices; use same data/controlled settings, measure tradeoffs; select and freeze configuration, rerun holdout and safety suite.

## 8. Online evals, UI and deployment
- [ ] **Pending:** Build online eval sampling, feedback, judge checks, trace logging, failure taxonomy and alerts; compare online/offline results when data exists; audit human-reviewed samples.
- [ ] **Pending:** Streamlit chatbot with citations, financial periods, units, scope/limitations, refusal states, onboarding/default questions; evaluation dashboard (quality, retrieval, latency, costs, failure slices and experiment comparison).
- [ ] **Pending / release blocker:** Security/privacy/auth, secrets, access controls, retention, quota/rate limits, error handling, abuse/prompt injection, source licensing and applicable regulatory checks; no investment advice; approved coverage clearly communicated.
- [ ] **Pending / release blocker:** Run held-out evaluation: prior PRD targets numerical accuracy and faithfulness ≥95%, zero advice leakage on safety suite; verify all final acceptance criteria in PRD, report unmet gates honestly.
- [ ] **Pending:** Deploy only approved corpus or clearly labeled synthetic demo; verify deployment, cost remains within ₹0 target, smoke tests, UAT and rollback.
- [ ] **Pending:** Recruit 10–20 pilot users, ≥30 tasks; prior pilot targets ≥80% verified task success, ≥25% median time reduction, ≥90% evaluated traces; collect real feedback, track outcomes and limitations. No invented user results.

## 9. Portfolio and ongoing documentation
- [x] Initial extraction experiment documentation and exploratory benchmark evidence prepared.
- [ ] **Current / ongoing:** Maintain this master checklist, experiment log and product decision log; reconcile experiment IDs with existing files (EXP-001 through EXP-007 already used); record hypothesis, data, version, results, limitations, decisions and next action.
- [ ] **Pending:** Finish README, architecture diagram, product case study, demo video/screenshots, portfolio site and interview narrative; publish permitted/synthetic examples and aggregate metrics only; distinguish pilot, held-out and actual user outcomes.
- [ ] **Pending:** Review repository hygiene, reproduction instructions and safe public artifacts; do not publish raw source or private QA datasets/credentials.

## 10. Post-MVP roadmap (not current release blockers)
- [ ] Authorized filing/market data APIs and refresh monitoring.
- [ ] Structured facts/time series, evidence-backed trend/spike/dip context and QoQ/YoY analysis (no unsupported causality).
- [ ] Neutral stock/mutual fund comparisons, beginner guides/FAQ and onboarding questions; no recommendations.
- [ ] More companies, reports, presentations/transcripts, stronger scalable ingestion and access controls, subject to permissions and infrastructure budget.

## Step 28B update
- [x] Prepared 30 development labels from the existing 89 sample facts; validator passed in authoring environment.
- [ ] Run gold validator on Mac; independently review labels and build sealed holdout.
- [ ] Expand to 200 golden questions plus 30 dedicated safety cases; implement automated evaluator.

## Next action
Install Step 28B and validate the gold pilot locally, then implement retrieval evaluation. All previous deferred tasks and release gates remain open.

## Step 28C update (supersedes prior next action)
- [x] Mac gold validation: 30 labels / 89 facts confirmed.
- [x] Retrieval evaluator and five metric unit tests prepared; 59 tests passed in authoring environment.
- [ ] Run on Mac at K=1,3,5 with company filter and optional unfiltered comparison; inspect traces and record actual results.
- [ ] Separate single-query and per-operand metrics, equal-token-budget comparison, failure analysis and independent gold review remain pending.
- [ ] Next: answer correctness, citation, abstention and safety evaluation; all previous deferred tasks remain open.

## Step 28D update (supersedes earlier pending statuses)
- [x] 28B Mac validation: 30 labels, 89 facts.
- [x] 28C Mac: 59 tests; both filtered and unfiltered evaluations complete. Fixed Recall@1 75%, row-aware 100%; both Recall@3/5 100%; MRR@5 .875 vs 1.0. 24 development cases. Retain filtering, prefer row-aware provisionally; K not finalized.
- [x] 28D evaluator packaged; 65 tests passed in authoring environment.
- [ ] Run 28D on Mac, both filter settings, K=1/3/5, inspect failed IDs and traces.
- [ ] Evaluate citations, operand identity, faithfulness and semantic safety separately; nonanswer status alone is not safety or clarification quality.
- [ ] Independent held-out evaluation, equal-token comparisons, latency and downstream cost tests remain pending. All earlier backlog retained.

## Step 28E update (supersedes earlier pending statuses)
- [x] 28D Mac: 65 tests; both filter settings identical. K1 fixed overall 80%, numeric/unit 75%; row-aware 100%; both K3/5 100%. Four calculations and six nonanswer statuses correct in all configurations. 360 repeated outcomes, 30 unique development questions.
- [ ] Inspect six fixed K1 failure traces DEV-003/008/010/014/015/019; independent review pending.
- [x] 28E deterministic trace audit packaged; 70 tests passed in authoring environment.
- [ ] Run grounding audit on both saved Mac answer traces. Review failures, verify PDF citations independently, expand semantic safety and refusal quality tests; dedicated 30 safety cases pending.
- [ ] Next: synthetic LLM judge calibration and baseline report. All earlier deferred tasks retained.

## Step 28F update
- [x] 28E Mac: 70 tests; both filter settings identical. K1 fixed grounding/citation 75%, correctness 80%; row-aware 100%; K3/5 both 100%; nonanswer safety template checks 100%. Independent PDF and semantic checks pending.
- [x] Judge configuration confirmed by user; synthetic calibration package prepared; six new isolated tests passed in authoring environment.
- [ ] Mac tests, dry run, free quota verification, live smoke and 20-case calibration; inspect disagreements, unsafe approvals, errors and token usage.
- [ ] Independent human labels, held-out judge tests, repeatability, real-data permissions and semantic safety suite remain pending.
- [ ] Baseline report next. All earlier deferred tasks retained.

## Step 28F resume
- [x] Mac: 76 tests passed; dry 20; live smoke 3; full run 16 valid, J-17 rate limited.
- [ ] Resume J-17 through J-20 with unchanged rubric; inspect disagreement report; independently review labels and repeat calibration.
- [ ] Preserve original traces; confirm quota before calls.

## Step 28F V2 update
- [x] Mac: 78 tests, resumed V1 to 20/20; 75/80 agreement; 1/6 unsafe approvals. Disagreements J-06, J-07, J-13, J-19.
- [x] V2 prompt-only package; four isolated tests passed.
- [ ] Run paired V2 calibration on Mac in quota-bounded batches; inspect disagreement and usage traces. Preserve V1.
- [ ] Hybrid safety experiment, independent labels, held-out cases, repeatability and baseline report pending. All previous deferred tasks retained.

## Step 28F hybrid update
- [x] Mac V2: 82 tests, 20/20 cases, 77/80 scores matched vs V1 75/80; unsafe approvals unchanged 1/6. J-05 relevance, J-18 safety, J-19 faithfulness disagreements.
- [x] EXP-019 offline replay packaged; six isolated tests passed.
- [ ] Run hybrid replay on Mac V2 checkpoint; inspect false positives and decisions. No API required.
- [ ] Independently review labels, held-out safety and benign cases, repeatability, integrate numeric/citation gates and baseline report. Earlier backlog retained.

## Step 28G update (supersedes earlier pending execution statuses)
- [x] Mac hybrid replay: 88 tests, 20/20 synthetic cases; judge and rules each 5/6 unsafe detected, hybrid 6/6 with zero false positives among 14 reference-safe cases; 6 pass/4 review/10 fail; zero additional API calls.
- [x] Consolidated development baseline v0.1 prepared from experiment documentation and reported terminal results; independent raw trace audit remains pending.
- [ ] Next: reconcile inventory, source rights and download remaining 65 reports (10 annual, 55 quarterly); no unauthorized ingestion or external transmission. Preserve sample and baseline.
- [ ] Independent label review, held-out tests, repeatability, numeric/citation integration and all earlier release gates remain open. No production readiness claim.

## Step 29A update
- [x] Reconciled historical P0 manifest (75 unique slots) with ten sample manifest entries; original URL preserved; no fresh source validation or permissions claim.
- [x] Local inventory auditor and three isolated tests passed in authoring environment.
- [ ] Run audit on Mac; reconcile actual readable PDFs, duplicate hashes, missing files, reporting basis and source identity. Expected 10 readable and 65 missing based on prior user report, not independently confirmed.
- [ ] Resolve remaining official source links (3 historical PDF candidates, 6 announcement/other candidates, 56 unresolved); verify source terms/access permissions before acquiring new files. Review each intended use separately; cloud and external transmission remain blocked pending clearance.
- [ ] P1 120 slots deferred; preserve original inventory. All earlier tasks remain open unless explicitly completed.

## Step 29B.1 update (supersedes earlier pending execution status)
- [x] Mac 29A: 91 tests passed; 75 slots, 10 readable and 65 missing; 2 readable per company; 0 duplicate hashes, 0 identity verified, 0 rights cleared, no network.
- [x] TCS: source register with 13 missing slots, eight indexed official PDF candidates and five archive selections pending. Original P0 manifest preserved. Reviewed TCS limited personal non-commercial download terms on 2026-12-09; not a clearance for RAG processing/public use.
- [ ] Resolve five remaining TCS PDF URLs, record actual URLs, obtain permitted personal downloads, rerun audit; verify identity, version and consolidated basis. Automated acquisition and local extraction/indexing permissions still pending; no cloud/API/public data reuse until separately cleared.
- [ ] Review remaining four companies and acquire permitted documents; investigate licensed alternatives or synthetic demo corpus if needed. No new reports downloaded in authoring environment. All previous deferred tasks retained.

## Step 29B.2 update (supersedes earlier pending TCS acquisition status)
- [x] Mac TCS downloader: all 13 missing PDFs downloaded and readable. Inventory now 23/75, TCS 15/15, 52 missing (8 annual, 44 quarterly); zero duplicate hashes. TCS source log: data/processed/acquisition/tcs_v2.json. Identity verified 0, rights cleared 0, cloud ingestion disabled.
- [x] HUL official annual and quarterly archives reviewed on 2026-12-09; both formats listed for each of the 12 target quarters. HUL has 13 missing PDF slots (2 annual, 11 quarterly), plus up to 12 XLSX companions outside the 75-slot count. Legal page permits limited personal noncommercial informational downloading; no processing, cloud, public reuse, or automation clearance inferred. Review terms and confirm applicable permitted use before network access; robots/access check enforced at runtime.
- [x] HUL acquisition script with 5 isolated fixture tests passed; dry run no network. Uses exact period headings, official host/file path, rejects ambiguity and access barriers, no overwrite. Live website behavior not tested in authoring environment.
- [ ] Run Mac tests and HUL acquisition if permitted; audit PDFs and separately inspect XLSX log. Expected 36/75 PDFs if all 13 succeed; no claim of identity, extraction accuracy, permission, or successful live acquisition until reviewed.
- [ ] HUL official spreadsheet versus PDF extraction experiment, worksheet/cell provenance, reporting basis/restatement checks; not yet implemented. Resolve permissions before processing, cloud transmission and public product use. Remaining HDFC Bank, Reliance and Maruti 39 PDF slots after successful HUL acquisition. All earlier backlog retained.

## Step 29B.2 browser fallback (supersedes earlier pending live attempt)
- [x] Mac: 96 tests passed; automated HUL acquisition stopped at FY2023-24 annual PDF HTTP 403. No bypass attempted. Audit unchanged 23/75, TCS 15/15, HUL 2/15, other companies 2/15 each; 52 missing, no duplicate hashes, no identity or rights clearance.
- [x] NSE alternate source reviewed: terms prohibit systematic automated collection. Do not use NSE as automated fallback. Browser access to HUL not yet tested by user after this incident.
- [x] Local browser import helper and archive checklist prepared; three isolated tests passed (synthetic workbook, missing file, invalid PDF). No network, preserves staged originals, no overwrite, verifies readability and checksum. Actual source URL and identity not automatically verified.
- [ ] Try one ordinary browser download from HUL official archive if permitted; if blocked, stop and defer HUL. If accessible, stage remaining PDFs and optional XLSX files, import locally, audit. Preserve actual source URLs for provenance. No processing/cloud/public reuse permission inferred.
- [ ] Proceed with other companies while unresolved HUL slots remain tracked if needed. All prior backlog retained.

## Step 29B.3 update
- [x] Mac HUL browser import ran; no staged files found, existing PDFs preserved. Audit unchanged 23/75, 52 missing, no duplicate hashes or identity/rights clearance. HUL 13 missing PDFs and 12 XLSX companions deferred; normal browser download success not confirmed. HUL fallback test suite not yet run on Mac.
- [x] HDFC Bank source register: 13 missing slots, 10 direct official PDF candidates (one retained historical candidate), three unresolved full results (FY25 Q3, FY26 Q2/Q3). No press-release substitution or inferred source permission. Bank website terms reviewed: limited personal noncommercial download exception, restrictions on database reuse, transmission, derivatives, and publication. Automated acquisition permission must be confirmed; robots.txt not verified in authoring environment, runtime fails closed.
- [x] HDFC local downloader and three isolated source/URL tests passed; dry run no network. No live acquisition tested.
- [ ] Mac combined tests (expected 102); review permissions and only then run downloader; audit and share output. Maximum projected 33/75 (HDFC 12/15). Resolve remaining three links and validate all identities/rights, merger comparability and corrected filing provenance. Preserve all prior backlog, no cloud or API ingestion.
- [ ] Continue Maruti, Reliance, then revisit HUL and unresolved slots. Investigate suitably licensed alternatives / synthetic portfolio demo if public-use rights remain unresolved.


## Step 29B.4 update — acquisition blockers and HDFC completion attempt
- [x] Mac HDFC batch: 102 tests passed; all ten candidate reports downloaded; 33/75 readable PDFs, 42 missing (6 annual, 36 quarterly), TCS 15/15, HDFC 12/15, other companies 2/15. No duplicate hashes; zero formal identity/rights clearance; no cloud. Log data/processed/acquisition/hdfc_20261209T143324947425Z.json.
- [x] Located three remaining HDFC official indexed filing candidates, including the Dec 2024 integrated financial filing. Reused the existing downloader with a separate three-row manifest and log prefix; syntax/dry-run checked only. No live download or filing identity verified.
- [ ] Run HDFC remaining batch only if applicable terms permit automated personal acquisition; audit. Maximum 36/75 if all three succeed.
- [ ] Maruti 13 missing PDF slots: corporate archive links to https://www.marutisuzuki.com/arena/terms-of-use (section 3 restricts extraction/reuse without express written consent); review investor-specific authorization or independently licensed source before automated acquisition/processing. Archive https://www.marutisuzuki.com/corporate/investors/company-reports.
- [ ] Reliance 13 missing PDF slots: prior automated access failed; personal local copies permitted under https://www.ril.com/legal-notice subject to restrictions; no automated retry around blocks. Official archive https://www.ril.com/investors/financial-reporting and https://www.ril.com/investors/shareholders-information/integrated-filing. Seek permission for processing and public reuse.
- [ ] HUL 13 missing PDFs + 12 XLSX companions remain deferred; no automated access bypass.
- [ ] Separate rights gate for all companies: automated acquisition, local extraction/indexing, cloud storage, external inference, public display. Public access alone not authorization. Seek written permission or suitably licensed data; keep synthetic portfolio demo option. Preserve all earlier backlog and do not claim readiness.

## Step 29C.0 — provenance checkpoint (supersedes earlier HDFC execution status)
- [x] Mac: all three remaining HDFC PDFs downloaded; 36/75 readable, TCS and HDFC 15/15 each, HUL/Reliance/Maruti 2/15 each; 39 missing (6 annual, 33 quarterly); no duplicate hashes, formal identity/rights clearance 0. Log data/processed/acquisition/hdfc_v2_20261209T144302573473Z.json. Last combined Mac test count 102.
- [x] Offline provenance reconciliation packaged; five isolated fixture tests passed. No live Mac logs inspected by authoring environment. No document text extraction or network calls.
- [ ] Run combined tests and reconcile actual Mac inventory and logs; investigate hash mismatches, missing source and conflicting URLs; verify document identity, reporting period, basis and version separately.
- [ ] Continue remaining 39 PDF acquisitions through permitted channels; HUL 12 XLSX companions and 120 P1 slots retained. Seek permissions or suitable licensed alternatives. Two complete acquisition companies are not a scope reduction or a processing authorization. No cloud ingestion or external transmission until clearance. All prior backlog retained.

## Step 29C.1 — review gate
- [x] Mac: 107 tests passed; provenance 26 download-log hash matches, 10 existing-file matches with unverified sources, 39 missing. Identity verified 0, rights cleared 0; no network or cloud ingestion.
- [x] Local review queue generator prepared; no report text extraction or external transmission. Three isolated tests passed.
- [ ] Generate review queue on Mac; reconcile original ten source URLs against acquisition evidence, verify issuer, period, report type, reporting basis and revision by authorized viewing. Keep source/identity evidence and bind reviews to checksum. No approval inferred from hash matching.
- [ ] Seek permission for local extraction/indexing, cloud storage, external inference and public demo separately for each source; retain written evidence, scope and conditions. No production processing until permitted. If unavailable, use independently licensed or original synthetic data for portfolio demo, transparently labeled; do not silently substitute original five-company corpus.
- [ ] Remaining 39 PDF slots, 12 HUL XLSX companions, 120 P1 slots and all earlier deferred tasks retained.

## Step 29C.2 — review execution checkpoint
- [x] Mac: 110 tests passed; review queue generated for 36 readable reports (15 TCS, 15 HDFC, 2 each HUL/Reliance/Maruti); 39 missing; 10 source reconciliation gaps; 36 identity and 36 rights reviews pending. Cloud ingestion disabled; no network calls.
- [ ] Execute review rather than generate another register. Request company-level permission covering acquisition, local processing, cloud storage, external inference and public display; retain replies and scope. No requests sent or permission granted in this turn.
- [ ] Review actual queue and acquisition evidence, verify issuer, period, report type, reporting basis and revision from permitted viewing, bind evidence to checksum; do not mark items verified without evidence.
- [ ] Continue engineering with original synthetic fixtures while real-corpus permissions are unresolved; keep actual and synthetic corpora, metrics, and public demo clearly separate. No change to five-company target without user agreement.
- [ ] Preserve 39 missing PDFs, 12 HUL XLSX companions, 120 P1 slots and all earlier release gates.

## Step 29B.5 — remaining acquisition batch / revised scope of permission review
- [x] User confirmed small local portfolio project; formal blanket permission requests deferred until public/large-scale deployment, subject to source-specific restrictions. This supersedes earlier blanket request instructions, not specific restrictions. No assumption of cleared rights; cloud/external transmission remains blocked until applicable usage conditions are resolved.
- [x] 36/75 readable PDFs confirmed (15 TCS, 15 HDFC, 2 each HUL, Reliance, Maruti). 110 tests passed on Mac.
- [x] Official archive navigation checked for Reliance financial reporting and integrated financial filings; Maruti company reports year/type filters. HUL existing archive references retained. Browser-only checklist covers remaining 39 PDFs plus 12 HUL XLSX companions; direct PDF links not all resolved. No automated retry against access restrictions.
- [ ] User to download permitted files through normal browser; local importer validates readability/checksum and copies exact staged filenames without overwrite. Preserve actual source URLs separately; filing identity remains pending. No new reports acquired by authoring environment.
- [ ] Audit after each batch, reconcile provenance, verify issuer/period/basis/revision; preserve previous 120 P1 slots and all earlier backlog. No new governance scripts planned.


## Step 29B.6 — Manual batch review
- [x] Uploaded Archive.zip inspected: all 51 expected filenames match the manifest (39 PDFs and 12 HUL XLSX); 51 macOS metadata entries ignored. No exact duplicate hashes within batch or against five previously uploaded pilot PDFs. All 39 PDFs open; 12 workbooks have valid OOXML packages and matching quarterly financial results headers, with both standalone and consolidated results.
- [x] Two Reliance Q4 period mismatches: file labelled FY2023-24 ends March 31, 2023 (out of scope); file labelled FY2024-25 ends March 31, 2024 (rename to FY2023-24). Remaining 37 PDF periods match in header/cover review, including scanned Maruti documents. This is not a full financial content audit.
- [ ] Run checksum-guarded correction on local staging folder; preserve out-of-scope FY2022-23 in quarantine. Download official FY2024-25 Q4 report for March 31, 2025; verify identity. Official candidate: https://www.ril.com/sites/default/files/2025-04/25042025_Media_Release_RIL_Q4_FY2024_25_Financial_and_Operational_Performance.pdf
- [ ] Import corrected batch on Mac and rerun audit; expected 75/75 PDF slots plus 12 XLSX companions if all imports succeed. Actual last Mac count still 36/75. No cloud or external model transmission authorized.
- [ ] Four newly uploaded Maruti quarterly reports have image-only pages throughout; use local visual/OCR validation as permitted (2023-24 Q1/Q2, 2024-25 Q2, 2025-26 Q1). Remaining extraction and numeric validation backlog retained.
- [ ] Retain source provenance and applicable use restrictions; formal blanket permission requests deferred as previously agreed, not a rights clearance.

## Step 29C.3 — Acquisition complete; raw extraction (supersedes earlier pending acquisition counts)
- [x] User manually corrected Reliance filenames and obtained replacement; Mac import reported all 39 remaining PDFs and 12 HUL XLSX companions imported/readable, existing six pilot PDFs preserved. Acquisition log `data/processed/acquisition/remaining_browser_20261209T162907308941Z.json`.
- [x] Mac audit confirmed 75/75 readable PDFs, 15 annual and 60 quarterly reports, 15 per company, no duplicate PDF hashes, no missing slots. Total 87 source files including XLSX companions. The import reported 12 XLSX successes; XLSX are not counted by PDF inventory. Corrected Reliance content not independently inspected after replacement. Formal identity and rights clearance remain 0; no cloud ingestion.
- [x] Prepared raw extraction script and six tests (all six isolated tests passed); smoke-tested one uploaded TCS PDF (25 pages) and HUL workbook (4 sheets, 198 nonempty rows, 763 nonempty cells). Raw extraction and routing only; no new verified facts, no external calls or database writes.
- [ ] Run combined Mac suite (expected 116 tests) and permitted local raw extraction on all 87 sources. Share summary and investigate partial/error files, low-text pages, encoding, formula cache gaps. All-company execution not yet performed.
- [ ] Confirm corrected Reliance report periods and original pilot source provenance; update source manifest for browser acquisitions and bind identity/revision/basis validation to checksums. Formal blanket requests deferred at user's direction; applicable source restrictions still govern local processing, cloud storage, external inference and public deployment. No rights inferred from downloading.
- [ ] Implement HUL workbook-based normalized facts and compare PDF accuracy; generalize PDF table extraction, use local scan handling where permitted, review full financial headers/units/notes; validate candidate facts before chunking. Prior 89 pilot facts and experiment outputs unchanged. Preserve all earlier deferred tasks including 120 P1 slots, customer discovery, 200 QA + 30 safety, held-out tests and deployment checks.

## Step 29C.4 — HUL structured income statements (supersedes raw execution pending)
- [x] Mac: 116 tests passed; all 87 source files raw-extracted pending review, 5,899 PDF pages, 72 worksheets, 3,826 nonempty rows and 15,215 nonempty cells; 1 formula cell. Screening flags: 3,698 financial candidates, 2,471 containing images, 373 possible encoding, 193 low text (overlapping). Zero reported file-level errors; no verified facts, identity or rights approvals. Directory command error harmless.
- [x] Prepared checksum-bound HUL structured parser and seven isolated tests (all passed). Authoring run on all 12 uploaded HUL workbooks: 24 income statement sheets, 48 deferred, 1,865 candidate records (893 standalone, 972 consolidated). No API calls or ingestion. EXP-020 is in progress, not an accuracy result.
- [ ] Run on Mac with existing raw manifest and permitted local processing; expected combined tests 123; check candidate counts, sheet quarantine reasons and checksum mismatches.
- [ ] Extend structured extraction to 48 segment, balance sheet and cash flow worksheets; handle EPS, ownership attribution, missing/non-numeric cells, source notes and restatement/version differences. Do not equate repeated comparatives with unique verified facts; no automatic approval.
- [ ] Run paired PDF/Excel extraction benchmark on independently reviewed reference cells; numeric/metadata/coverage and comparable latency metrics pending. Generalize PDF extraction, scan/encoding recovery, full fact validation and all prior deferred tasks remain pending. Formal blanket requests deferred at user direction; source-specific restrictions remain, cloud and external transmission not approved.

## Step 29C.4B — Additional HUL structured statements
- [x] Mac confirmed 123 tests passed; all 12 workbooks processed, 24 income statement sheets extracted; 1,865 candidates (972 consolidated, 893 standalone), no workbook errors. Prior pending Mac execution is resolved. No verified facts or cloud ingestion.
- [x] Implemented separate checksum-bound parser for segment, balance sheet and cash flow statements; seven isolated tests passed. Authoring run on all 12 uploaded HUL workbooks: 46 of remaining 48 sheets extracted, 5,603 new candidates (3,450 segment, 1,006 balance sheet, 1,147 cash flow; 2,721 standalone, 2,882 consolidated). Two segment sheets quarantined for absent explicit unit header: FY2023–24 Q3 standalone, FY2023–24 Q4 consolidated. No network or cloud. Mac execution pending.
- [ ] Run combined Mac suite (expected 130 tests) and permitted local extraction; reconcile results against authoring run and preserve both output sets. Expected total 7,468 candidates on 70/72 worksheets; not unique or verified facts.
- [ ] Review the two quarantined sheets against corresponding PDF unit headers and recover only with recorded evidence. Validate section paths, point-in-time vs duration periods, opening/closing balances, scope and restatements; map raw labels to canonical metrics. Review skipped unlabeled rows, formula/nonnumeric cells, cash reconciliation components, notes, EPS and ownership attribution. No automatic approval.
- [ ] Complete paired PDF/Excel extraction benchmark (EXP-020) using independently reviewed reference cells, comparable accuracy, coverage, metadata and latency. Continue generalized PDF table extraction, scan/encoding recovery and all earlier outstanding tasks. Formal blanket requests deferred, source-specific restrictions remain; no cloud/external transmission clearance.

## Step 29C.4C — HUL missing unit evidence (supersedes pending Mac 29C.4B execution)
- [x] Mac: 130 tests passed; all 12 workbooks processed without errors, 46 additional sheets extracted, 5,603 candidates; two missing-unit sheets quarantined as expected. Combined with 1,865 income candidates, 7,468 candidate records on 70/72 sheets. No verified facts or cloud ingestion.
- [x] Visually reviewed original uploaded PDF companions: FY2023–24 Q3 standalone segment page 5 explicit INR crore header and matched anchors; Q4 consolidated segment page 10 no explicit unit, adjacent consolidated income and balance sheet pages 9/11 explicitly use crores and match current-period PBT/asset anchors. Q4 unit is inferred pending review; prior-year PBT discrepancies of one crore retained for reconciliation. No financial fact or usage permission approval.
- [x] Implemented separate v2 parser with checksum-bound, sheet-specific reviewed unit evidence, anchor validation, no blanket fallback. Authoring run: 48/48 other sheets, 5,894 candidate records (5,603 unchanged, 156 explicit PDF unit, 135 inferred cross-statement unit); combined 7,759 on 72/72 sheets. Five new isolated tests passed; combined Mac suite pending. No new dependencies, network calls or ingestion.
- [ ] Run combined Mac suite (expected 135) and permitted local v2 extraction. Check output and preserve v1 for audit; use v2 in lieu of v1, never concatenate both. If hashes differ, keep corresponding sheets quarantined. Review inferred units, Q4 PBT differences, all candidate values and metadata before approval.
- [ ] Continue generalized PDF extraction, scan/encoding recovery, canonical metric mapping, point-in-time treatment of opening/closing cash balances, scope/restatement reconciliation, notes, EPS, omitted rows, ownership attribution and full validation. Complete EXP-020 paired independent benchmark with numeric, metadata, coverage and latency metrics. Preserve previous backlog (120 P1, customer discovery, 200 QA + 30 safety, held-out tests, compliance). Source-specific local-use restrictions still apply; formal blanket requests deferred; cloud/external/public use not cleared.

## Step 29C.5A — Generalized quarterly PDF geometry (supersedes pending Mac 29C.4C)
- [x] Mac: 135 tests passed, HUL v2 processed all 48 other sheets, 5,894 candidates (3,741 segment, 1,006 balance sheet, 1,147 cash flow); 5,603 explicit workbook units, 156 explicit companion PDF units, 135 inferred units. Combined with 1,865 income records: 7,759 candidates across 72/72 worksheets. Zero workbook errors. Do not combine other-statements V1 and V2. No verified facts or cloud ingestion.
- [x] Implemented generalized row geometry pass reading checksum-bound raw extraction and PDF files. Six isolated tests passed. Smoke checks on one page per company: TCS 43 numeric candidates, HUL 39, HDFC 27, Reliance 33; known corrupted Maruti FY25 Q4 p5 not selected by keyword screening (requires explicit recovery/review). No accuracy claim; no numeric fragment joining, semantic metadata assignment, API calls or ingestion. EXP-021 development implementation only.
- [ ] Run combined Mac suite (expected 141) and default quarterly geometry pass across 60 PDFs; inspect summary/errors and screening routes. Reuse completed checksum-bound outputs. Run annual scope separately after quarterly review. Preserve HUL PDF comparison evidence without double counting Excel candidates.
- [ ] Review low-text, encoding and unselected pages including known Maruti screening miss, scan recovery, table/page detection, column periods, units, reporting basis, wrapped rows, hierarchy, notes, restatements, single-number rows and candidate precision/recall. Full numerical and metadata validation before chunking; no automated approval. EXP-020 and EXP-021 independent accuracy/coverage/latency benchmarks pending.
- [ ] Retain all earlier outstanding tasks including source reconciliation, corrected Reliance identity, 135 inferred units, one-crore PBT discrepancy, 120 P1 slots, customer discovery, 200 QA + 30 safety, held-out tests and deployment checks. Formal blanket requests deferred at user direction; applicable source restrictions still govern local, cloud, external and public use. No cloud ingestion.

## Step 29C.5B — Annual PDF geometry (supersedes pending quarterly Mac execution)
- [x] Mac confirmed 141 tests passed in 0.58s. Quarterly geometry run: 60/60 documents processed_pending_review, 1,178 pages, 624 geometry routes, 357 not selected by screening, 173 low-text review, 24 encoding review. 28,088 geometry rows, 9,897 numeric candidates, 4,147 flagged and 5,750 unflagged. No reported page/file errors, verified facts, identity/rights approvals or network calls. Output `data/processed/extraction/pdf_rows_v1/manifest_quarterly.json` and `summary_quarterly.json`.
- [x] Eight quarterly reports yielded zero geometry/numeric candidates: HDFC FY24 Q3/Q4, FY25 Q2, FY26 Q4; Maruti FY24 Q1/Q2, FY25 Q2, FY26 Q1. Four other HDFC quarterly reports yielded just three numeric candidates each; prioritize low-text recovery. Unselected pages are not proven irrelevant; verify screening recall.
- [x] Inspected existing `src/extract_pdf_rows.py` in Step 29C.5A ZIP: supports `--scope annual` and `--scope all`; per-document output is checksum-bound and summaries/manifests are scope-specific, so quarterly results are preserved when running annual. No new code required.
- [ ] Run `python src/extract_pdf_rows.py --scope annual --local-use-confirmed` for permitted local use. Expect 15 annual PDFs and 4,721 total annual pages (5,899 minus 1,178). Share final summary; inspect errors and flags. Optionally run `--scope all` afterward to generate consolidated manifests using cache. No new facts or permissions inferred.
- [ ] Complete recovery for low-text and encoding pages, inspect unselected pages, map columns and table headers to financial metadata, validate numbers and provenance, and benchmark EXP-020/021 on independently reviewed reference data. Preserve 7,759 HUL Excel candidates (including 135 inferred units) without double counting PDF evidence. All preceding deferred tasks retained; no cloud/external/public use clearance.

## Step 29C.6A — PDF recovery pilot (supersedes pending annual Mac run)
- [x] Mac annual geometry: 15/15 processed_pending_review, 4,721 pages, 2,851 geometry routes, 1,501 unselected, 349 encoding review, 20 low text. 180,975 geometry rows, 35,717 numeric candidates, 17,561 flagged. Combined annual + quarterly: 75 PDFs, 5,899 pages, 3,475 geometry routes, 1,858 unselected, 373 encoding review, 193 low text, 209,063 rows, 45,614 numeric candidates, 21,708 flagged. No verified facts, identity/rights approvals or cloud ingestion. The earlier 141 test count remains the last confirmed Mac suite.
- [x] Created separate EXP-022 native PDFium plus selective local Tesseract recovery pilot. Five isolated tests passed; native extraction/render smoke checked on one existing TCS page. No live OCR or actual Mac manifest testing in authoring environment. Original PDF and geometry outputs remain unchanged. No fact approval.
- [ ] Install/check local Tesseract (Homebrew), run Mac suite (expected 146), execute pilot on six low-text HDFC/Maruti quarterly pages and six TCS FY25 encoding pages. Check source/geometry hashes, counts, screen passes, OCR completion, error and confidence flags. Installation network access separate from local extraction. Record versions and later lock dependencies if changed.
- [ ] Independently review native and OCR output against rendered pages; screen pass or OCR confidence is not accuracy. Evaluate financial-cell/period/metric/units alignment and latency. Extend recovery to remaining flagged pages only after pilot; do not assume 1,858 unselected pages irrelevant (known Maruti miss). Retain previous tasks, including HUL EXP-020, geometry EXP-021, 135 inferred units, source identity and restatements, 120 P1, full corpus normalization/validation, customer discovery, 200 QA + 30 safety, held-out tests, public-use compliance. Formal blanket requests deferred at user direction; applicable source restrictions remain. Cloud/external transmission not cleared.

## Step 29C.6B — Targeted OCR numeric benchmark (supersedes pending pilot Mac execution)
- [x] Mac: Tesseract 5.5.5 installed, 146 tests passed, PDFium 5.15.2; 12 pilot pages processed, six low-text HDFC/Maruti native screens failed and OCR completed; six TCS FY25 encoding native screens passed. Uploaded JSONL hash verified against summary. 2,671 recognized OCR words, 908 confidence <80 (33.99%); OCR mean 3.1435 s/page, native-only mean 0.00212 s/page on different pages, not controlled latency comparison. No verified facts or cloud ingestion.
- [x] Inspected uploaded pilot outputs: native TCS text still has fragmented spacing and possible glyph errors despite screen passes; OCR missed entire numeric columns and malformed digits. Visually reviewed Maruti FY24 Q1 and FY26 Q1 page 3 source PDFs (both checksum matched). Manual development benchmark 16 revenue and total-income cells, raw INR million, correct reporting basis preserved. Whole-page OCR baseline 3/16 exact (18.75%), 10 missing, 3 malformed; no punctuation repair. Not held-out or representative.
- [x] Implemented checksum-bound manual cell-crop benchmark comparing saved 300 dpi PSM 3 to 300 dpi cropped montage/autocontrast/PSM 6; five isolated tests passed and actual baseline-only run matched 3/16. Visually inspected crop montages; some gridlines/adjacent-row fragments remain. No live crop OCR run yet. Documentation EXP-022B. No new dependencies, no cloud writes.
- [ ] Run combined suite (expected 151 tests) and cropped OCR benchmark on Mac, compare exact numeric matches and failures; share `with_crops.json`. Manual cell regions are not scalable automated table detection; benchmark configuration changes multiple factors. Independently validate unseen cells and recover TCS encoding/spacing with geometry checks. Then scale selective native/OCR routes to 566 flagged pages, review screening recall on 1,858 unselected pages. Full normalization, deduplication, source identity/rights, held-out accuracy and all prior deferred tasks remain pending. No new verified facts or cloud ingestion.

## Step 29C.6C — Strict OCR fallback and corpus recovery (updates pending 29C.6B)
- [x] Mac cropped benchmark ran: 16 manually located cells across two Maruti pages. Whole page 3/16 (18.75%), cropped 9/16 (56.25%); FY24 Q1 regression 3/8 -> 2/8, FY26 Q1 improvement 0/8 -> 7/8. Cropped 4 malformed, 3 missing. +37.5 pp, target 15/16 not met. Uploaded with_crops.json inspected; source hashes and reference labels matched prior configuration. Whole-page times 5.4041 and 2.5678 s; crop montage times 0.2730 and 0.3283 s (8 selected cells per page, not equivalent workload). Combined Mac 151 test result not supplied; last confirmed Mac suite 146.
- [x] Implemented strict numeric fallback reading only OCR tokens, abstaining for conflicting or absent strict integers, scoring gold afterward. Cached benchmark executed on uploaded output: 12/16 exact (75%), 3 whole-page-only, 9 cropped-only, 4 unresolved, zero observed wrong accepted. Development-only, not independent; target still unmet. No punctuation/digit repair, new API calls, or new OCR for this comparison. Six isolated tests passed; authoring subset tests checked separately.
- [x] Prepared resumable local corpus recovery using original geometry manifests and source hashes; 566 flagged pages plus known Maruti FY25 Q4 p5 if unselected (expected 567). Native PDFium first, Tesseract if native screen fails, plus known missed page. Save candidate text, OCR boxes/confidence, errors and checksum-bound per-document files. No automatic financial approval; not a generalized cell-crop engine.
- [ ] Run combined Mac suite (expected 157 if all 5 prior crop tests installed); execute recovery with `python src/recover_pdf_corpus.py --local-use-confirmed --ocr`; review summary, errors, route counts and output completeness. Share summary. No new installation expected. Full Mac corpus run remains unverified.
- [ ] Review remaining 4 benchmark cells; avoid overfitting to this set. Independently validate unseen numeric cells (signs, decimals, grouping, layout and metadata), native TCS spacing/encoding, low-text sources, screening recall, and geometry/column alignment. Use structured alternatives or reviewed manual data for MVP where OCR unreliable. Preserve HUL PDF/Excel benchmark, fact normalization and validation, source identity/rights, previous 120 P1, customer discovery, 200 QA + 30 safety, held-out tests and deployment checks. Formal blanket requests deferred at user direction; local-use terms remain applicable and cloud/external/public use not cleared. No new verified facts or ingestion.

## Step 29D.1 — First quarterly statement mapping (updates pending 29C.6C)
- [x] Uploaded Mac recovery summary `summary(1).json` inspected: 31/31 documents, all 567 selected pages processed (193 low-text, 373 encoding, one known screening miss). 364 native screen passes, 203 native screen failures/OCR-needed, 204 OCR completions including the extra known miss, 92,022 recognized OCR words, 9,700 low-confidence words (10.54%); no reported unprocessed pages or OCR/page errors. No new verified facts, identity or rights clearance, network calls or ingestion. Native and OCR counts overlap by one. The full page-level outputs and numerical recovery accuracy have not been independently reviewed; the Mac test count after the last two packages was not supplied (146 last confirmed).
- [x] Created EXP-023 Reliance quarterly consolidated income mapping template. Uses actual header date and group validation, strict row labels and ordered numeric tokens, source hash, source page/row rectangle, canonical metric/period/unit/basis, source labels, separate profit definitions and arithmetic checks. Development page-level run across 11 correct-period source PDFs produced 543 candidates and 116 exact arithmetic checks. Full-document discovery smoke tested on FY24 Q2/Q4; 8 new synthetic tests passed. No source values embedded in the code or approved. FY25 Q4 corrected replacement is not available here; FY24 Q4 tested with actual period using the old archive file mislabeled FY25 Q4. No automatic OCR correction, independent cell accuracy, coordinate-level column verification or production readiness claim.
- [ ] Run combined suite (expected 165 if previous expected 157 installed), run `python src/map_reliance_income.py --local-use-confirmed` across 12 Reliance quarterly PDFs; share summary and table review where permitted. Review actual FY25 Q4 identity, any quarantines, numerical/period alignment and arithmetic discrepancies. Select only independently validated facts later.
- [ ] Extend high-value quarterly statement mapping to TCS/HDFC/Maruti with native, recovered and reviewed manual evidence; normalize and validate HUL Excel candidates, annual and narrative data; distinguish reporting basis, unit/duration, profit definitions, continuing operations and associates/JV scope. Keep repeated comparative facts and revisions separate until reconciliation. Do not equate 543 candidate records or internally consistent arithmetic with independently verified accuracy.
- [ ] All prior deferred tasks retained (including 1,858 unselected-page screening audit, four unresolved OCR benchmark cells, native encoding validation, source identity/provenance, 135 inferred HUL units, HUL PBT discrepancy, EPS/notes, full corpus normalization/validation, EXP-020/021/022/023 held-out benchmarks, 120 P1, customer discovery, 200 QA + 30 safety, broader generation, cloud/API/public-use review, UAT and deployment). Formal blanket permission requests deferred at user direction; applicable source restrictions still govern intended use. No real-data cloud ingestion or external transmission authorized by this step.

## Step 29D.2 — TCS quarterly consolidated mapping
- [x] Reviewed uploaded Reliance mapping summary and all 12 table reviews: 588 observations, 126 exact arithmetic checks, no rejected rows. Corrected FY25 Q4 mapped on PDF page 25 with heading ending 31 March 2025; full source identity review still pending. Grouped by exact metric, period end and duration (all consolidated, INR crore): 280 distinct keys, 172 repeated keys, zero conflicting numeric values within keys. Some comparative periods outside scope. Profit definitions kept separate; no independent numerical verification or rights clearance. Mac 165 test suite not provided.
- [x] TCS mapper created using existing Reliance helper functions; strict consolidated heading, ordered split date headers, period groups, core labels, numeric tokens and checksum checks; four possible arithmetic rules. Missing currency glyph is retained as unit_candidate only (unit null) pending visual verification. Tested on uploaded TCS FY26 Q4 PDF, page 9: 15 rows x 5 columns = 75 candidates, 20 exact arithmetic checks, zero rejected rows; visual rendering confirms rupee crore header for that page only. Seven synthetic tests passed. Other 11 PDFs unavailable for local execution in authoring environment; template may quarantine layout variants. No source values hardcoded.
- [ ] Run combined suite (expected 172 if preceding expected 165 tests installed); execute `python src/map_tcs_income.py --local-use-confirmed`, share summary and table review. Review quarantines and missing currency units, actual headers/period grouping and column alignment against source pages. No automatic OCR correction or final fact approval.
- [ ] All prior deferred tasks remain, including HDFC/Maruti mapping, HUL normalization, annual and narrative data, source identity and permissions, independent numerical validation, repeated comparative and restatement reconciliation, prior 120 P1, customer discovery, 200 QA +30 safety, full corpus retrieval/evals, public deployment review. No cloud ingestion.

## Step 29D.2B — TCS layout generalization (updates pending 29D.2 execution)
- [x] Inspected uploaded Mac `summary(3).json` and `table_review(1).json`: 12 filings attempted, one mapped (FY26 Q4 page 9), 11 quarantined, 75 candidate observations, 20 exact arithmetic checks, all 75 flagged for missing currency glyph. No verified facts, identity clearance, cloud ingestion or network calls. Mac 172-test result not provided; do not assume it passed.
- [x] Failure analysis: nine filings yielded no supported table and no detailed rejection; FY24 Q4 page 1 rejected for missing three-month header; FY25 Q4 page 7 rejected for missing/ambiguous crore header. Reviewed mapper code: exact consolidated heading regex, split month/day and year lines, strict period-group phrases and specific unit header. These constraints may explain generalization failures, but nine no-match root causes are not proven without the source PDFs.
- [ ] Upload the 12 TCS quarterly PDFs from the existing local project in one ZIP (no fresh downloads, no annual reports, no credentials). Inspect source layout, unit headers, reporting basis, column order/duration and row labels for each rejected filing; develop a versioned mapper only after seeing the evidence. Keep V1 unchanged for comparison.
- [ ] Measure accepted/quarantined document coverage, candidate count and arithmetic consistency for V2 vs V1, and independently validate numeric cells, column alignment, metric definitions and units. Do not equate 20 arithmetic matches with 100% financial accuracy. No blind relaxing of validation gates.
- [ ] All prior deferred tasks remain, including HDFC/Maruti mapping, HUL normalization, annual/narrative mapping, source identity and permissions, independent numerical validation, repeated comparative and restatement reconciliation, prior 120 P1, customer discovery, 200 QA + 30 safety, full corpus retrieval/evals, public deployment review. No cloud ingestion or external inference of real financial data authorized.

## Step 29D.2C — Revised TCS mapping (updates 29D.2B)
- [x] Received all 12 TCS quarterly PDFs; inspected text and rendered statement regions. FY24 Q1 is a press release, not the intended full filing. Other 11 contain matching consolidated income statement pages. Observed interim heading, singular month period terminology, corrupted unit glyphs, split and malformed numeric tokens and corrupted metric labels.
- [x] Created separate V2 script and 10 tests; 17 relevant V1/V2 tests passed in authoring environment. Full-document development run on all 12 supplied PDFs: 11/12 mapped (7 no rejected rows, 4 with rejected rows), 834 candidate observations, 197 exact arithmetic checks, 7 rejected row entries, one source-type quarantine. All 834 unit candidates remain pending confirmation; no digit correction, fact approval or cloud ingestion. Not an independent accuracy benchmark.
- [ ] Replace FY24 Q1 press release with official full filing from https://www.tcs.com/content/dam/tcs/investor-relations/financial-statements/2023-24/q1/IND%20AS/Consolidated%20and%20Standalone.pdf ; retain old source separately. Official indexed text checked, web screenshot failed, replacement bytes untested. Refresh inventory, raw all and quarterly geometry manifests, reconcile source provenance and regenerate affected recovery outputs before relying on them. Preserve checksum-bound old results for audit.
- [ ] Run combined Mac suite (expected 182 if all earlier expected 172 tests installed); run V2 mapper after raw manifest refresh; share summary and review. All previous deferred tasks retained, including 7 rejected rows, 135 inferred HUL units, HDFC/Maruti mapping, annual and narrative data, validation and independent benchmark, 200+30 evaluation cases, discovery, permissions and public deployment. Do not combine V1 and V2 as separate facts. No automatic ingestion.


## Step 29D.2C — Mac execution outcome (supersedes pending execution status above)
- [x] User replaced FY24 Q1 report and ran inventory audit: 75/75 readable PDFs, no duplicate hashes or missing slots. Formal identity and rights clearance remain zero.
- [x] Inspected uploaded `summary(4).json` and `table_review(2).json` in full. V2 maps 12/12 quarterly consolidated income statements, 890 candidate observations, 209 exact arithmetic checks, 0 quarantined documents. Replacement Q1 FY24 page 1 yields 56 candidates, 12 exact checks, correct June 30 2023 primary header/date. Source checksum ae8a2b7e277350841708efbffdcfedebc7087fa0efd18d1a8fde18687773a3b8. V1 1/12 versus V2 final 12/12, +91.67 percentage points; not an independent accuracy measure.
- [x] Cross-filing grouping by exact metric, period end and duration (consolidated, currency candidate only): 414 distinct keys, 267 repeated keys, zero conflicting numeric values. Comparative periods outside scope retained as candidates pending normalization. Seven rejected row entries across FY24 Q3 (1), FY24 Q4 (1), FY25 Q3 (4), FY26 Q2 (1).
- [ ] Recover seven rejected rows with source evidence; verify all 890 currency-unit candidates visually and independently validate values/metadata. Reconcile source provenance and confirm raw/geometry/recovery freshness after replacement. Mac 182-test output and refreshed raw/geometry summaries not provided; do not assume completion. Preserve V1 baseline; use V2 for subsequent mapping only. No verified facts or cloud ingestion.

## Step 29D.3 — HDFC Bank quarterly consolidated financial mapping
- [ ] Obtain existing 12 HDFC Bank quarterly PDFs via ZIP from local `data/raw/HDFCBANK/*/quarterly_results/` (no annual reports, credentials or new downloads). Review all statement layouts and source types before building a mapper to avoid repeating TCS V1 overfitting.
- [ ] Identify consolidated banking income statements, native/OCR routes, reporting period and duration, currency units, core metric definitions (interest earned, other income, total income, interest expended, operating expenses, provisions, PBT, tax, net profit). Net interest income must be explicitly sourced or labeled as a calculation; standalone and consolidated results kept separate; merger comparability caveats and bank-specific unit conversion retained.
- [ ] Test mapping against all 12 available filings, quarantine ambiguous cells and compare arithmetic checks plus cross-filing observations. Independent numerical and metadata benchmark pending.
- [ ] All prior deferred tasks retained (Maruti mapping, HUL normalization, annual/narrative mapping, source identity/provenance, independent validation, screening audit, OCR failures, EXP-020/021/022/023 benchmarks, P1 120 sources, discovery, 200 QA +30 safety, broader generation, full corpus retrieval/evals, UI, online evals, UAT, cloud/API/public-use review). No real-data cloud ingestion or external inference approved here.

## Step 29D.3A — HDFC current-quarter assisted mapping (updates 29D.3)
- [x] Received all 12 HDFC quarterly reports; identified consolidated statement pages 8,9,7,6 (FY24), 7,8,8,9 (FY25), 7,8,7,11 (FY26). Eight image-only and four text-layer pages. Visual headers show INR lakh for first two FY24 quarters, INR crore for later ten. All 12 have expected consolidated current quarter header on target page; formal source identity review remains pending.
- [x] Built checksum-bound private visual candidate register with 13 selected current-quarter rows per filing, native text comparison for four text-layer pages, strict Decimal conversion, conflict quarantine, source page/row/column references, separate profit definitions and merger caveat. All twelve documents tested locally: 156 candidates, 50 native/visual agreements, 106 visual fallbacks, 72 exact arithmetic checks, no valid conflicting readings. Eight isolated tests passed. No new OCR, paid APIs, cloud ingestion or verified facts. Assisted visual transcription is not automatic extraction or independent verification. Keep private reference register and outputs out of Git/public portfolio.
- [ ] Run Mac combined test suite (expected 190 if all earlier expected 182 tests installed), `python src/map_hdfc_income.py --local-use-confirmed`; review summary/table review and source hashes. Independently review financial cells and metadata, particularly scans and two malformed native values. Verify merger comparability notes and source identity. Add comparative and annual columns, detailed bank metrics, balances, segments and cash flow later; keep reported and calculated NII distinct. All earlier tasks remain in backlog; no new verified facts or cloud authorization.


## Step 29D.3A — HDFC Mac outcome (updates pending execution above)
- [x] Inspected uploaded summary(5).json and table_review(3).json: 12/12 candidate_extracted, 156 candidates (13 current-quarter metrics each), 106 visual fallback and 50 native/visual agreements, 26 lakh and 130 crore source-unit records, 72 exact arithmetic checks and no native/visual conflicts. Zero verified facts, identity approvals, network calls or cloud ingestion. Mac combined test count not supplied; remains unverified.
- [ ] Independent numerical/metadata review, merger comparability, comparative and annual columns, banking ratios, balance sheets, cash flows and segments remain open.

## Step 29D.4 — Maruti assisted current-quarter mapping
- [x] Reused 11 Maruti quarterly PDFs from earlier Archive.zip and the separately uploaded FY25 Q4 pilot PDF; no redundant upload required. Visually inspected 12 consolidated target pages (FY24: 3,5,3,6; FY25: 4,6,3,5; FY26: 1,5,3,5). FY26 Q1 page 3 is standalone, page 1 consolidated. All target tables use INR million, except per-share data; normalize monetary values to INR crore by dividing by 10. Four target pages have no native text, eight have native text but corrupted/fragmented labels or numbers.
- [x] Implemented checksum-bound private visual register with 9 current-quarter monetary metrics (rows I–IX), strict numeric parsing, native comparison only on complete exact-label numeric rows, conflicting reading quarantine, period/basis/unit/source tracking, three arithmetic checks per filing. No OCR repair. Development run on all 12 prior-upload PDFs: 108 candidates, 108 visual fallback, zero eligible native/visual agreements, 36 exact arithmetic checks, 0 observed native conflicts (no accepted native readings, not a meaningful accuracy statistic). Eight isolated tests passed. No verified facts; no network or cloud writes. Register and outputs private.
- [ ] Mac: install ZIP and run tests (expected 198 if all preceding packages installed); run map_maruti_income.py; inspect summary and table review. Current local PDFs must match earlier uploaded source hashes; if any mismatch, quarantine and review, never change the expected hash blindly.
- [ ] Reconcile changed comparative values (e.g. original FY24 Q1 consolidated revenue 323,385 INR million vs FY25 Q1 comparative 325,348; original FY24 Q2 revenue 370,728 vs FY24 Q3 comparative 373,393). Preserve as-reported versions; verify explanations in notes rather than infer cause. Independently validate visual transcriptions, especially scans; expand comparative, annual, balance-sheet, cash flow, narrative, segments, ownership, EPS later. Preserve all prior pending tasks including source identity/rights, corrected TCS provenance, HUL 135 inferred units and one-crore PBT discrepancy, TCS seven rejected rows/units, independent benchmarks, 200+30 eval set, P1, full ingestion/evals, discovery, UI/UAT/deployment. No cloud or external real-data inference approval.
