# Step 37C — Local evaluation monitoring dashboard

This is a static, aggregate-only dashboard for the FinLens owner pilot. It does not repair or validate the judge, change serving, authorize the candidate, or deploy any web service. The first judge experiment approved all 50 responses, including the seven labeled failures across groups; the candidate also failed its reserved gate. Keep both results visible.

From the FinLens root in the active virtual environment:

```bash
python -m pytest tests/ -q
python src/build_eval_dashboard.py --local-use-confirmed
```

Expected on the owner's existing 593-test installation: 597 tests. The package adds four tests; the available development subset passed 236 tests. Tests exercise synthetic report rendering, denominator handling, escaping, repeat snapshots and rejection of tampered judge input. End-to-end execution against the actual local financial corpus is not tested here.

The builder verifies frozen prior artifacts through the shadow harness, checks the evidence database, checks the exact reported Step 37B input, model metadata, result and code digests, and recomputes judge summary counts. The event database is opened read-only. Current online reviews and frozen judge metrics are intentionally distinct; a snapshot mismatch is noted rather than silently updating the historical judge metrics. An unexpected hash or missing file stops the build. Do not edit hashes or rerun frozen experiments to bypass an error; inspect the mismatch first.

Open the exact `dashboard` path printed by the command in your browser, or locate the newest timestamped folder under `data/processed/extraction/mvp_evidence_approval_v1/eval_dashboard_v1/`. Each run preserves previous snapshots. No new dependencies, model inference, model download, or external network use. The output HTML contains no JavaScript or remote assets and is not a real-time monitoring service. It reports aggregate results, not raw questions, answers, evidence passages or event IDs. The source database and original judge inputs remain local. Offline labels are automatic proxies, online labels are owner reviews, and questions can overlap across groups. No independent gold or production metrics are claimed. For the next judge experiment use a stronger independent model and a balanced, separately reviewed challenge set before considering automated release gating.
