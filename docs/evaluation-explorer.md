# Evaluation Explorer

The static page at `evaluation/index.html` is a case-level view of the historical FinLens experiments. It is not a live monitoring service and does not execute the model.

## Build locally from reviewed, staged files

```bash
python scripts/build_evaluation_explorer.py
open evaluation/index.html
```

The builder deliberately reads the Git index (`git show :<path>`) rather than the working directory. Stage reviewed source artifacts before building. It checks frozen judge inputs, results, model metadata and code; retrieval and reserved-reader results; reserved-reader dataset; and final challenge dataset and code hashes. It records SHA-256 values of its source blobs. This verifies consistency with recorded artifacts, not independent correctness of the labels. The generated page contains the reviewed record data embedded as escaped JSON; it uses no external scripts, fonts or requests. Review the rendered content before staging it. To rebuild after a new review, stage the reviewed artifacts first and run the builder again. Do not edit historical result files to change metrics.

## What the views measure

- Golden dataset: 50 reference questions, not a scored run.
- Retrieval: 16 executed holdout retrieval cases (20 holdout questions include four policy/clarification cases not executed by retrieval). Ranking metrics are on narrative answerable cases. A gate pass is not end-to-end accuracy.
- Reader candidate: 40 reserved cases with recorded responses, traces and proxy checks. Citation/reference correctness and near-miss rejection are separate.
- Final challenge: 25 cases including cross-session rejection. Original summaries retain statuses and check flags, not raw response text.
- Judge: 50 frozen inputs/results, model-only and hybrid group metrics. Filter verdict describes agreement with a reference label; a mismatch is not itself the original answer's correctness. False passes use labeled failures as denominator, false fails use labeled passes. Uncertain/invalid outputs remain visible. Reference groups can overlap.
- Shadow: 18 paired historical events, 10 owner review verdicts; 4 smoke and 14 owner events. Scored pass rate excludes uncertain/unreviewed labels. Review coverage counts all recorded reviews. Unexpected answers and abstentions use the corresponding expected-status denominators. Latencies exclude model load and are sequential measurements, not controlled latency comparisons. Event-level filter is fail if any reviewed variant failed, pass if both passed, otherwise unreviewed.
- Experiment metrics: nine original summary snapshots with full recorded KPIs, in addition to the major case-level views.
- Local usage: seven actual research interaction turns, not accuracy.

Release decisions remain unchanged: local research MVP demonstration only, no promotion of experimental reader, no automated judge approval, no production deployment. Owner-approved JSON exports replace personal event database distribution; no independent labels are claimed. Exact historical replay using the frozen judge inputs requires a separate validated replay entrypoint. Original acquisition files and exact model versions are required for runtime checks.
