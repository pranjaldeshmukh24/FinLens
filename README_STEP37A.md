# FinLens Step 37A — Local online evaluation (shadow mode)

The reserved gate failed (35/40, four unexpected answers). This is an owner-only instrumentation harness, **not a release**. The unchanged Step 36C.2 extractive baseline supplies the displayed response; the complete Step 36E.3A candidate runs separately and its output is stored for reviewer inspection only. Neither is production-validated. The baseline may abstain on answerable questions. No threshold tuning, new models, cloud transmission, public deployment or corpus expansion.

## Run from the FinLens project root, with the existing virtual environment

```sh
python -m pytest tests/ -q
python src/online_eval_shadow.py --local-use-confirmed smoke --log-local-content
python src/online_eval_shadow.py --local-use-confirmed session --log-local-content
```

The smoke command appends four previously seen queries; repeated runs append new events. Session loads both existing models once, accepts one question at a time, and exits on `/quit`, EOF or Ctrl-C. Smoke and owner-session events are counted separately. The displayed result is the baseline only; candidate text is never included in the normal response. The two paths are executed sequentially in this local implementation; no asynchronous task or real multi-user traffic. Do not equate reported per-path latency with interactive wall-clock latency.

Both commands explicitly opt into local storage of raw questions, responses, source citations, extracted passages, model traces, and code/model/database provenance. Avoid personal information and secrets. Do not commit, synchronize, or upload `online_eval_shadow_v1/events.sqlite3`; it is not encrypted. The CLI creates new files with a restrictive umask; existing directories and backups are not managed. The evidence database remains read-only. Previous evaluation artifacts are verified and not modified. The new event DB is append-only through the provided commands (not a tamper-proof audit log).

## Reviewer workflow

Copy an event ID from the terminal output. Inspect is a reviewer-only command and includes the unvalidated shadow response:

```sh
python src/online_eval_shadow.py --local-use-confirmed inspect EVENT_ID
```

Check the question and both responses against the approved evidence, not the entire report or outside knowledge. Record one review per variant; this is owner review, not independent gold. For example, for the smoke question about Maruti's total year-end outlets, **only after checking the actual outputs**:

```sh
python src/online_eval_shadow.py --local-use-confirmed review EVENT_ID --variant baseline --expected insufficient_evidence --verdict pass --reason "Only additions, not total outlets, are supported"
python src/online_eval_shadow.py --local-use-confirmed review EVENT_ID --variant candidate --expected insufficient_evidence --verdict fail --reason "Returned additions instead of total outlets"
```

Expected statuses: `answer_as_reported`, `answer_with_attribution`, `insufficient_evidence`, `clarify`, `restricted`, `unknown`. Verdicts: `pass`, `fail`, `uncertain`. A pass requires the right status but a matching status does not establish accuracy: manually check all claims, qualifiers, relevance, completeness and citations. Unknown expected status requires uncertain. Reviews cannot be overwritten with this CLI. Do not use the example verdicts without checking actual results.

```sh
python src/online_eval_shadow.py --local-use-confirmed summary
```

Aggregate report includes event counts, status counts, per-path latency, disagreement, candidate errors, manual review coverage and pass rate, unexpected answers and answerable abstentions among labeled cases. Unreviewed queries are not scored; uncertainty is excluded from manual pass-rate denominator. A zero count without labels is not proof of safety. No raw question, evidence, or reason text is included in summary output. Share aggregate output, not raw database. Summary requires no model loading. Model and artifact lineage is checked at the beginning of each inference session. Smoke/owner data is not independent validation.

Tests use synthetic fixtures and mocked model outputs; the actual model/corpus path must be smoke-tested locally. No new dependencies or downloads required. Step 37B will evaluate automated judgment against human labels; do not treat this harness as an automated semantic correctness judge or a deployment gate.
