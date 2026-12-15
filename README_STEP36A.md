# Step 36A — Natural-language query planning (development only)

Install from project root, run `python -m pytest tests/ -q` (expected 484 with 472 baseline), then:

```
python src/route_local_query.py --local-use-confirmed evaluate
python src/route_local_query.py --local-use-confirmed plan "What was HDFC Bank’s consolidated interest earned for the quarter ended June 30, 2023?"
```

Outputs: `data/processed/extraction/mvp_evidence_approval_v1/query_routing_development_v1/{summary.json,case_results.json}`. The evaluation validates the frozen configuration/code, original holdout results, database and dataset digests. It refuses to overwrite an existing output folder. It only plans questions from the 30 development cases; no retrieval or model inference, no network, no answer generation. `plan` is a standalone diagnostic, not an authorized response interface.

The narrow English rule-based planner accepts supported company aliases, explicit metric labels, dates, period types and reporting bases, and annual report questions with explicit fiscal years. It routes recognizable investment advice, calculations and comparisons to policy; it asks for clarification on missing information. This is deliberately not a comprehensive safety classifier or general-language parser; ambiguous wording can still be misrouted. It does not derive scope/reporting version from reference labels. Those fields must be resolved separately before a financial answer can be generated; the development score compares only explicit fields and lane, not the full metadata contract. Narrative plans identify candidates only; they do not establish answerability. Policy and clarification results are routing diagnostics, not user-facing policy compliance scores. Holdout V1 was already observed; reserve a fresh benchmark for revised end-to-end evaluation. All original frozen scripts remain unchanged.

The 12 new tests include synthetic paraphrases and the existing development fixture. No real data/model has been run in the packaging environment. Share the actual development summary and regression test count.
