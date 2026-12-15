# FinLens Step 38B.1 — Direct question interface and bounded remediation

Additive local pilot. No previously frozen source, evidence, evaluation or UI files overwritten. No new dependencies or downloads. The old server remains runnable using src/finlens_ui.py. Stop it with Ctrl+C before starting this server.

1. Unzip into the FinLens project root.
2. `python -m pytest tests/ -q` (15 new tests; 621 total if the previous 606 are present).
3. `python src/finlens_conversational.py --local-use-confirmed --check` runs 12 diagnostic cases against the real approved corpus. Compare old/new status and reference values/phrases. It is not a fresh holdout or release gate. It writes no event log. Share aggregate output. A failed check is a diagnostic, not permission to serve the shadow QA output.
4. `python src/finlens_conversational.py --local-use-confirmed --log-local-content`
5. Type http://127.0.0.1:8765/ into the address bar (not an external referral link). Test the suggestions and direct queries. Stop with Ctrl+C.

The new view removes the company selector and uses text-based company identification already present in the router. It keeps a sticky composer and five financial starters. The bounded normalization layer handles full-form possessive, selected command prefixes and metric-first forms, and two narrow narrative paraphrases. Existing router, strict financial validator, evidence permissions, retrieval threshold and citation checks still apply. It does not generally solve narrative understanding; Reliance selling approach remains unsupported by the old narrow rule. No company comparisons, calculations, live prices, conversational memory, cloud calls, new evidence approvals, candidate release or judge release. The shadow QA model remains hidden.

Historical evaluation dashboard remains a historical snapshot. New raw questions and both pipeline outputs are saved in a separate unencrypted local SQLite event store under data/processed/extraction/mvp_evidence_approval_v1/ui_remediation_v1/events.sqlite3. Do not enter secrets, upload the database or commit it. The original event store remains untouched. `python src/finlens_conversational.py --local-use-confirmed --summary` reports the new store only, after submitting questions. The previous report tool still uses the original store. No independent validation or production deployment is claimed.

Next: version the policy, evidence permissions, answer schema and test suite for factual multi-company comparison. Existing locally approved records explicitly prohibit calculation and comparison: do not simply remove the guard or silently reuse permission flags. Review matched evidence for comparability; preserve historical evaluation labels. Keep investment advice restricted.
