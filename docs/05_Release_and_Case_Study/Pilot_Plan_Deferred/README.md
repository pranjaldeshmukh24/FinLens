# FinLens user pilot

No participants are included. Recruit 10–20 consenting adults who use financial reports. Give each person a fresh browser profile on a supervised machine with the same PDF collection and no saved history. Keep chat saving off. Avoid sharing an owner account. Ask only research questions. Enter one anonymous row per participant in a copy of pilot.csv.

1. Randomly balance sequence AB (PDF first) and BA (FinLens first). Independently alternate which prompt in the pair goes to each method. Record the pair and prompt assignment in task_pair.
2. Give one practice task. Time both real tasks from opening the question through locating and checking the sources. Stop after five minutes, record 300 seconds and a zero for an incomplete task. Use 1 for completion only if a reviewer confirms the scope, answer and source. Record both successes and failures.
3. Have a reviewer check each numerical claim against the original PDF or workbook, including units and time period. Have a second reviewer independently check source support for each factual claim. Reconcile disagreements before entering counts. Use the last four columns for FinLens only. An appropriate refusal may have zero numerical claims.
4. Run `python3 pilot/measure.py pilot/pilot.csv` from the app folder. The script returns fractions. Empty denominators return null. Median time reduction uses 1 minus FinLens time divided by PDF time for pairs where both tasks were verified. Report the paired count and both completion rates to expose selection effects.

| Pair | Prompt 1 | Prompt 2 |
|---|---|---|
| A | Find TCS consolidated FY25 revenue from operations and its source page. | Find Reliance consolidated FY25 revenue from operations and its source page. |
| B | Compare HDFC Bank group net profit in FY25 Q3 and FY26 Q3. Verify the percentage. | Compare TCS profit for the period in FY25 Q2 and FY26 Q2. Verify the percentage. |
| C | Find TCS’s FY25 zero waste target and its deadline. | Find Reliance’s FY25 net zero objective and its deadline. |
| D | Find Maruti’s FY26 consolidated profit margin using revenue from operations. | Find TCS’s FY26 consolidated profit margin using revenue from operations. |

The proposed thresholds are 95% numerical accuracy, 95% source support, 25% median time reduction and 80% verified completion. This small exploratory pilot cannot establish broad reliability. Ask each participant which citation was hardest to verify and what they expected when an answer was missing. Group failures into extraction, search, calculation, interpretation and interface problems. Turn recurring issues into new development cases while reserving fresh, unseen cases for evaluation.
