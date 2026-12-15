# Evaluation summary

Snapshot: 15 December 2026. Source: recorded owner terminal results and consolidated evaluation report. Distinct test sets and stages; do not aggregate into one accuracy score.

| Experiment | Passed / total | Interpretation |
|---|---:|---|
| Retrieval development | 24/24 | Calibration |
| Frozen retrieval holdout | 14/16 | Two irrelevant narrative candidates accepted |
| Extractive baseline development | 30/30 | Known development cases |
| Fresh baseline answer challenge | 14/30 | 16 unnecessary abstentions |
| Integrated reader regression | 80/80 | Known cases, not independent |
| Reserved reader candidate | 35/40 | Four unexpected answers; release blocked |
| Query remediation | 12/12 | Targeted replay; previously 7/12 |
| Authorized arithmetic | 10/10 | Six allowed operations, four blocked |
| Final serving challenge | 22/25 | 8/11 answerables and 14/14 non-answer cases; three unnecessary restrictions |
| Software tests | 664/664 | Owner-reported on Mac after dashboard tests; not an AI quality score |

The final challenge is AI-authored and code-aware, not an independent holdout. Zero unexpected answers in its 14 negative cases does not establish safety on other questions.

## Judge experiment

50 local model calls. All seven labeled failures across the reference groups were accepted. Failure detection was zero; the groups may overlap and are not independent. An always-pass judge can appear accurate on an imbalanced set, so this judge was not promoted.

## Local activity

Seven latest application turns: five authorized pair operations, one unsupported request, one context clarification. No latest single-lookup shadow events. Activity counts are not scored accuracy.

## Release

Production release blocked; no candidate or automated judge promotion. This public-facing starter is a simulated interface with fictional examples only.
