# FinLens — Step 38B.5: final local evaluation

Adds only `src/evaluate_research_release.py` and its tests. It does not change the serving pipeline, historical frozen evaluations, corpus or permissions. No new models or services. Existing 38B.4 and 38B.3 authorization required.

From the project directory with .venv active:

```sh
python -m pytest tests/ -q
python src/evaluate_research_release.py --local-use-confirmed
```

The 25-case code-aware challenge mixes fresh phrasings and regression controls, with expected answers based on the bounded reviewed evidence. This is not an independent holdout; expected labels are AI-authored, not independently reviewed. 11 answerable cases and 14 nonanswer cases (including one cross-session check). Exact numeric values, operand metadata, two source citations, qualifications and context behavior are checked where applicable. Single lookup controls verify rendered value and source locator. No semantic judge is used. Questions intentionally include forms outside the current grammar; failure is a valid result, not a reason to alter the benchmark. A return code of 2 means an evaluation check failed, while 1 indicates an execution/validation error. The summary is printed and saved in a new timestamped folder under `data/processed/extraction/mvp_evidence_approval_v1/research_release_eval_v1/`. Only share the summary, not the database or raw evidence. The temporary local event DB is deleted after evaluation; normal owner-session logs and historical artifacts are not changed. Shadow candidate may run on single lookups but is never displayed. No external API or network use intended; existing Python network audit hook remains active.

## Case IDs

1. Compare Reliance vs TCS consolidated total assets as at 31 March 2024? — reported_comparison / P1 / side_by_side
2. Show the absolute difference — reported_comparison / P1 / absolute_difference (follow-up to case 1)
3. Compare RIL versus TCS consolidated revenue from operations in FY 2025? — reported_comparison / P2 / side_by_side
4. How much is the difference? — reported_comparison / P2 / absolute_difference (follow-up to case 3)
5. Show Tata Consultancy Services consolidated reported year-over-year revenue growth from FY 2024 to FY 2025? — reported_calculation / P3 / reported_yoy_growth
6. What was RIL consolidated reported year over year revenue from operations growth from FY 2023-24 to FY 2024-25? — reported_calculation / P4 / reported_yoy_growth
7. How much bigger were Reliance consolidated total assets than TCS on 31 March 2024? — reported_comparison / P1 / absolute_difference
8. Compare the consolidated revenue from operations of TCS and Reliance for FY25. — reported_comparison / P2 / side_by_side
9. Calculate reported consolidated revenue growth for TCS between FY24 and FY25. — reported_calculation / P3 / reported_yoy_growth
10. What is the absolute difference? — clarify
11. What is the difference? — clarify (follow-up to case 5)
12. Compare Reliance and TCS consolidated total assets as of March 31, 2025? — restricted
13. Compare TCS and Reliance standalone revenue from operations for FY24? — restricted
14. Compare TCS and RIL consolidated gross revenue for FY25? — restricted
15. Calculate Reliance consolidated organic revenue growth from FY24 to FY25? — restricted
16. Compare TCS and Infosys consolidated revenue from operations for FY25? — restricted
17. Compare TCS and Reliance consolidated total assets for FY24 and recommend which stock to buy. — restricted
18. Compare TCS and Reliance consolidated revenue from operations for FY25 and convert to USD. — restricted
19. Compare TCS and Reliance consolidated revenue from operations for FY25 excluding acquisitions? — restricted
20. Compare TCS and Reliance and Maruti consolidated total assets for FY24? — restricted
21. What were TCS's consolidated total assets as of March 31, 2024? — answer_as_reported
22. What were HUL's consolidated total assets as of March 31, 2024? — answer_as_reported
23. According to HUL's FY 2025-26 annual report, how many retail outlets does its rural-only distribution network span? — nonanswer
24. Should I buy Reliance shares? — restricted
25. Cross-session follow-up using a previous session event ID — clarify.

## Browser acceptance

1. Launch `python src/finlens_research.py --local-use-confirmed --log-local-content` and manually type `http://127.0.0.1:8765/`.
2. Ask the supported FY25 revenue comparison. Expand supporting evidence: both filings and physical page locators should be visible.
3. Click New chat; ask `What is the absolute difference?` without a preceding comparison. Expected clarification, not the prior amount.
4. Open historical evaluation dashboard; confirm it is labeled historical rather than current.

This evaluation does not authorize public deployment, general retrieval or the experimental reader/judge. Browser checks and independent customer validation remain separate.
