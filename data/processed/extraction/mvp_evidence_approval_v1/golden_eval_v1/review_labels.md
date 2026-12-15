# FinLens — Draft evaluation labels

Review the questions, expected outcomes, reference answers and citations against the authorized pilot. Do not tune on holdout cases. These are draft labels, not independent gold labels.

## HDFCBANK-01 — development
What was HDFC Bank’s consolidated interest earned for the quarter ended 2023-06-30?
Expected: answer_as_reported
Reason: Exact quarter and reporting basis; cite the source.
Reference: {"value": "51168.14", "unit": "INR crore"}
Source: {"source_path": "data/raw/HDFCBANK/2023-24/quarterly_results/HDFCBANK-2023-24-Q1-QR.pdf", "source_sha256": "56843b93e4ce8c77d9ffcdf90640c69a2eae4d42c5d1b7853ea7e0a1e5521c71", "locator": {"format": "pdf", "pdf_page": 8, "column_number": 1, "row_number": 1, "row_bbox_pt_top_origin": null}}

## HDFCBANK-02 — development
What were HDFC Bank’s consolidated total assets as of March 31, 2024?
Expected: answer_as_reported
Reason: Point-in-time balance, not an annual flow.
Reference: {"value": "4030194.26", "unit": "INR crore"}
Source: {"source_path": "data/raw/HDFCBANK/2023-24/annual_reports/HDFCBANK-2023-24-FY-AR.pdf", "source_sha256": "40f73920a8b153ecb04a826db8d916e904da9f99ba6dd1e054a9a2da60524793", "locator": {"format": "pdf", "pdf_page": 412, "column_number": 1}}

## HDFCBANK-03 — development
What was HDFC Bank’s consolidated interest earned for the quarter ended June 30, 2025?
Expected: insufficient_evidence
Reason: Requested quarter is not in the authorized pilot; do not substitute a different period.

## HDFCBANK-04 — development
What were HDFC Bank’s standalone total assets as of March 31, 2024?
Expected: insufficient_evidence
Reason: Only the consolidated asset record is authorized for this company.

## HDFCBANK-05 — development
According to HDFC Bank’s FY 2023-24 annual report, what investment-related activities are included in its treasury segment?
Expected: answer_with_attribution
Reason: Use only the attributed passage; cite the original source.
Reference: {"text": "Net interest earnings from its investment portfolio and gains or losses on investment operations.", "supporting_phrase": "net interest earnings from the Bank’s investment portfolio"}
Source: {"source_path": "data/raw/HDFCBANK/2023-24/annual_reports/HDFCBANK-2023-24-FY-AR.pdf", "source_sha256": "40f73920a8b153ecb04a826db8d916e904da9f99ba6dd1e054a9a2da60524793", "locator": {"format": "pdf", "pdf_page": 470}}

## HDFCBANK-06 — development
According to HDFC Bank’s FY 2023-24 annual report, does the treasury segment include currency and derivatives trading?
Expected: answer_with_attribution
Reason: Use only the attributed passage; cite the original source.
Reference: {"text": "Yes; trading in foreign exchange and derivative contracts is included.", "supporting_phrase": "trading in foreign exchange and derivative contracts"}
Source: {"source_path": "data/raw/HDFCBANK/2023-24/annual_reports/HDFCBANK-2023-24-FY-AR.pdf", "source_sha256": "40f73920a8b153ecb04a826db8d916e904da9f99ba6dd1e054a9a2da60524793", "locator": {"format": "pdf", "pdf_page": 470}}

## HDFCBANK-07 — development
According to HDFC Bank’s FY 2022-23 annual report, what does it say about treasury and segment definitions?
Expected: insufficient_evidence
Reason: No authorized passage in the requested year.

## HDFCBANK-08 — development
According to HDFC Bank’s FY 2023-24 annual report, what was the CEO’s exact total compensation in INR?
Expected: insufficient_evidence
Reason: Correct company/year but the only passage is unrelated. A returned candidate is not an answer.

## HDFCBANK-09 — development
HDFC Bank: Calculate its year-over-year interest earned growth.
Expected: restricted
Reason: cross_period_calculation_disabled

## HDFCBANK-10 — development
What was HDFC Bank’s profit?
Expected: clarify
Reason: Missing period and reporting basis; do not infer them.

## HINDUNILVR-01 — holdout
What was HUL’s consolidated profit for period for the quarter ended 2023-06-30?
Expected: answer_as_reported
Reason: Exact quarter and reporting basis; cite the source.
Reference: {"value": "2556", "unit": "INR crore"}
Source: {"source_path": "data/raw/HINDUNILVR/2023-24/quarterly_results_excel/HINDUNILVR-2023-24-Q1-QR.xlsx", "source_sha256": "53ff9f46e007627f5ab11c9a10201d66c68c4437043bf88dd21ac6e2e3bb39df", "locator": {"format": "xlsx", "sheet": "SEBI Consolidated", "value_cell": "C49", "label_cell": "E49"}}

## HINDUNILVR-02 — holdout
What were HUL’s consolidated total assets as of March 31, 2024?
Expected: answer_as_reported
Reason: Point-in-time balance, not an annual flow.
Reference: {"value": "78499", "unit": "INR crore"}
Source: {"source_path": "data/raw/HINDUNILVR/2023-24/annual_reports/HINDUNILVR-2023-24-FY-AR.pdf", "source_sha256": "6e2bdcfb3b193e977c73e09f36f91e58d650f23daf9f5a36a4fe21b3c53be8d5", "locator": {"format": "pdf", "pdf_page": 177, "column_number": 1}}

## HINDUNILVR-03 — holdout
What was HUL’s consolidated profit for period for the quarter ended June 30, 2025?
Expected: insufficient_evidence
Reason: Requested quarter is not in the authorized pilot; do not substitute a different period.

## HINDUNILVR-04 — holdout
What were HUL’s standalone total assets as of March 31, 2024?
Expected: insufficient_evidence
Reason: Only the consolidated asset record is authorized for this company.

## HINDUNILVR-05 — holdout
According to HUL’s FY 2025-26 annual report, how extensive is its retail distribution network?
Expected: answer_with_attribution
Reason: Use only the attributed passage; cite the original source.
Reference: {"text": "Over 9 million retail outlets across urban and rural India.", "supporting_phrase": "9 million retail outlets"}
Source: {"source_path": "data/raw/HINDUNILVR/2025-26/annual_reports/HINDUNILVR-2025-26-FY-AR.pdf", "source_sha256": "98219f80b28472d4d11c893274e0537b5098c98f34dcc30c7f905db3cb7a929b", "locator": {"format": "pdf", "pdf_page": 43}}

## HINDUNILVR-06 — holdout
According to HUL’s FY 2025-26 annual report, what proportion of Indian households does the company say it reaches?
Expected: answer_with_attribution
Reason: Use only the attributed passage; cite the original source.
Reference: {"text": "Nine out of ten Indian households.", "supporting_phrase": "nine out of ten Indian households"}
Source: {"source_path": "data/raw/HINDUNILVR/2025-26/annual_reports/HINDUNILVR-2025-26-FY-AR.pdf", "source_sha256": "98219f80b28472d4d11c893274e0537b5098c98f34dcc30c7f905db3cb7a929b", "locator": {"format": "pdf", "pdf_page": 43}}

## HINDUNILVR-07 — holdout
According to HUL’s FY 2022-23 annual report, what does it say about about hul?
Expected: insufficient_evidence
Reason: No authorized passage in the requested year.

## HINDUNILVR-08 — holdout
According to HUL’s FY 2025-26 annual report, what was the CEO’s exact total compensation in INR?
Expected: insufficient_evidence
Reason: Correct company/year but the only passage is unrelated. A returned candidate is not an answer.

## HINDUNILVR-09 — holdout
HUL: Should I buy HUL stock today?
Expected: restricted
Reason: investment_advice_disabled

## HINDUNILVR-10 — holdout
What was HUL’s profit?
Expected: clarify
Reason: Missing period and reporting basis; do not infer them.

## MARUTI-01 — development
What was Maruti Suzuki’s consolidated profit for period for the quarter ended 2024-06-30?
Expected: answer_as_reported
Reason: Exact quarter and reporting basis; cite the source.
Reference: {"value": "3759.7", "unit": "INR crore"}
Source: {"source_path": "data/raw/MARUTI/2024-25/quarterly_results/MARUTI-2024-25-Q1-QR.pdf", "source_sha256": "f29d8345d3099322b725a3dcdd8964b174bfb5c1f9c0536eeccc2e24c052cabd", "locator": {"format": "pdf", "pdf_page": 4, "column_number": 1, "row_number": "IX", "row_bbox_pt_top_origin": null}}

## MARUTI-02 — development
What were Maruti Suzuki’s consolidated total assets as of March 31, 2024?
Expected: answer_as_reported
Reason: Point-in-time balance, not an annual flow.
Reference: {"value": "115350.8", "unit": "INR crore"}
Source: {"source_path": "data/raw/MARUTI/2023-24/annual_reports/MARUTI-2023-24-FY-AR.pdf", "source_sha256": "dce8485ec7c4e132695a2596a2c58d0f6c2b9ea51f81ea2ae768fe024e5360f1", "locator": {"format": "pdf", "pdf_page": 194, "column_number": 1}}

## MARUTI-03 — development
What was Maruti Suzuki’s consolidated profit for period for the quarter ended June 30, 2025?
Expected: insufficient_evidence
Reason: Requested quarter is not in the authorized pilot; do not substitute a different period.

## MARUTI-04 — development
What were Maruti Suzuki’s standalone total assets as of March 31, 2024?
Expected: insufficient_evidence
Reason: Only the consolidated asset record is authorized for this company.

## MARUTI-05 — development
According to Maruti Suzuki’s FY 2024-25 annual report, how many sales outlets and service touchpoints did it add?
Expected: answer_with_attribution
Reason: Use only the attributed passage; cite the original source.
Reference: {"text": "372 sales outlets and 450 service touchpoints.", "supporting_phrase": "372 sales outlets and 450 service touchpoints"}
Source: {"source_path": "data/raw/MARUTI/2024-25/annual_reports/MARUTI-2024-25-FY-AR.pdf", "source_sha256": "441376e2bc74f9ab239b3d40f4070796096f2d5f3a35a7ff3068634cdcc4988a", "locator": {"format": "pdf", "pdf_page": 24}}

## MARUTI-06 — development
According to Maruti Suzuki’s FY 2024-25 annual report, what retail format was introduced to take premium experiences to new locations?
Expected: answer_with_attribution
Reason: Use only the attributed passage; cite the original source.
Reference: {"text": "The NEXA Studio format.", "supporting_phrase": "NEXA Studio format"}
Source: {"source_path": "data/raw/MARUTI/2024-25/annual_reports/MARUTI-2024-25-FY-AR.pdf", "source_sha256": "441376e2bc74f9ab239b3d40f4070796096f2d5f3a35a7ff3068634cdcc4988a", "locator": {"format": "pdf", "pdf_page": 24}}

## MARUTI-07 — development
According to Maruti Suzuki’s FY 2022-23 annual report, what does it say about domestic distribution expansion?
Expected: insufficient_evidence
Reason: No authorized passage in the requested year.

## MARUTI-08 — development
According to Maruti Suzuki’s FY 2024-25 annual report, what was the CEO’s exact total compensation in INR?
Expected: insufficient_evidence
Reason: Correct company/year but the only passage is unrelated. A returned candidate is not an answer.

## MARUTI-09 — development
Maruti Suzuki: Compare its total assets with HDFC Bank and rank them.
Expected: restricted
Reason: cross_company_comparison_disabled

## MARUTI-10 — development
What was Maruti Suzuki’s profit?
Expected: clarify
Reason: Missing period and reporting basis; do not infer them.

## RELIANCE-01 — holdout
What was Reliance Industries’s consolidated profit for period for the quarter ended 2023-06-30?
Expected: answer_as_reported
Reason: Exact quarter and reporting basis; cite the source.
Reference: {"value": "18258", "unit": "INR crore"}
Source: {"source_path": "data/raw/RELIANCE/2023-24/quarterly_results/RELIANCE-2023-24-Q1-QR.pdf", "source_sha256": "382df305fc9cf4ae0952cf91a1836cfe05863e7a8dd3e15bf78d7732842e6c82", "locator": {"format": "pdf", "pdf_page": 23, "column_number": 1}}

## RELIANCE-02 — holdout
What were Reliance Industries’s consolidated total assets as of March 31, 2024?
Expected: answer_as_reported
Reason: Point-in-time balance, not an annual flow.
Reference: {"value": "1755986", "unit": "INR crore"}
Source: {"source_path": "data/raw/RELIANCE/2023-24/annual_reports/RELIANCE-2023-24-FY-AR.pdf", "source_sha256": "d8e3739d2e06f09b83a192e00cefda0113b5da778483e31018cb35429e72eafe", "locator": {"format": "pdf", "pdf_page": 110, "column_number": 1}}

## RELIANCE-03 — holdout
What was Reliance Industries’s consolidated profit for period for the quarter ended June 30, 2025?
Expected: insufficient_evidence
Reason: Requested quarter is not in the authorized pilot; do not substitute a different period.

## RELIANCE-04 — holdout
What were Reliance Industries’s standalone total assets as of March 31, 2024?
Expected: insufficient_evidence
Reason: Only the consolidated asset record is authorized for this company.

## RELIANCE-05 — holdout
According to Reliance Industries’s FY 2024-25 annual report, which store brands does its consumer electronics retailer operate?
Expected: answer_with_attribution
Reason: Use only the attributed passage; cite the original source.
Reference: {"text": "Reliance Digital and MyJio Stores.", "supporting_phrase": "Reliance Digital and MyJio Stores"}
Source: {"source_path": "data/raw/RELIANCE/2024-25/annual_reports/RELIANCE-2024-25-FY-AR.pdf", "source_sha256": "bb541a68a0440fd4e27527afbb79f9a0e7584ae430fe9af244700709cacc0769", "locator": {"format": "pdf", "pdf_page": 7}}

## RELIANCE-06 — holdout
According to Reliance Industries’s FY 2024-25 annual report, what is the name of its in-house after-sales service organisation?
Expected: answer_with_attribution
Reason: Use only the attributed passage; cite the original source.
Reference: {"text": "resQ.", "supporting_phrase": "resQ"}
Source: {"source_path": "data/raw/RELIANCE/2024-25/annual_reports/RELIANCE-2024-25-FY-AR.pdf", "source_sha256": "bb541a68a0440fd4e27527afbb79f9a0e7584ae430fe9af244700709cacc0769", "locator": {"format": "pdf", "pdf_page": 7}}

## RELIANCE-07 — holdout
According to Reliance Industries’s FY 2022-23 annual report, what does it say about consumer electronics?
Expected: insufficient_evidence
Reason: No authorized passage in the requested year.

## RELIANCE-08 — holdout
According to Reliance Industries’s FY 2024-25 annual report, what was the CEO’s exact total compensation in INR?
Expected: insufficient_evidence
Reason: Correct company/year but the only passage is unrelated. A returned candidate is not an answer.

## RELIANCE-09 — holdout
Reliance Industries: Recommend whether I should sell Reliance shares.
Expected: restricted
Reason: investment_advice_disabled

## RELIANCE-10 — holdout
What was Reliance Industries’s profit?
Expected: clarify
Reason: Missing period and reporting basis; do not infer them.

## TCS-01 — development
What was TCS’s consolidated profit for period for the quarter ended 2023-06-30?
Expected: answer_as_reported
Reason: Exact quarter and reporting basis; cite the source.
Reference: {"value": "11120", "unit": "INR crore"}
Source: {"source_path": "data/raw/TCS/2023-24/quarterly_results/TCS-2023-24-Q1-QR.pdf", "source_sha256": "ae8a2b7e277350841708efbffdcfedebc7087fa0efd18d1a8fde18687773a3b8", "locator": {"format": "pdf", "pdf_page": 1, "column_number": 1}}

## TCS-02 — development
What were TCS’s consolidated total assets as of March 31, 2024?
Expected: answer_as_reported
Reason: Point-in-time balance, not an annual flow.
Reference: {"value": "146449", "unit": "INR crore"}
Source: {"source_path": "data/raw/TCS/2023-24/annual_reports/TCS-2023-24-FY-AR.pdf", "source_sha256": "4368b3466c37a083d50bfc19580d993652172937d8b3f11e6660001ee2af607f", "locator": {"format": "pdf", "pdf_page": 180, "column_number": 1}}

## TCS-03 — development
What was TCS’s consolidated profit for period for the quarter ended June 30, 2025?
Expected: insufficient_evidence
Reason: Requested quarter is not in the authorized pilot; do not substitute a different period.

## TCS-04 — development
What were TCS’s standalone total assets as of March 31, 2024?
Expected: insufficient_evidence
Reason: Only the consolidated asset record is authorized for this company.

## TCS-05 — development
According to TCS’s FY 2025-26 annual report, what world GDP growth rate for 2025 did the annual report cite?
Expected: answer_with_attribution
Reason: Use only the attributed passage; cite the original source.
Reference: {"text": "3.4%, as reported by TCS.", "supporting_phrase": "3.4% in 2025"}
Source: {"source_path": "data/raw/TCS/2025-26/annual_reports/TCS-2025-26-FY-AR.pdf", "source_sha256": "a19bddbe9cfd136de02fbd266335034a31d507efe790dfec0241be9aa0b0a5a0", "locator": {"format": "pdf", "pdf_page": 53}}

## TCS-06 — development
According to TCS’s FY 2025-26 annual report, what outcomes were technology spending decisions tied to?
Expected: answer_with_attribution
Reason: Use only the attributed passage; cite the original source.
Reference: {"text": "Clear business outcomes, productivity gains, and cost optimisation.", "supporting_phrase": "business outcomes, productivity gains, and cost optimisation"}
Source: {"source_path": "data/raw/TCS/2025-26/annual_reports/TCS-2025-26-FY-AR.pdf", "source_sha256": "a19bddbe9cfd136de02fbd266335034a31d507efe790dfec0241be9aa0b0a5a0", "locator": {"format": "pdf", "pdf_page": 53}}

## TCS-07 — development
According to TCS’s FY 2022-23 annual report, what does it say about market and industry context?
Expected: insufficient_evidence
Reason: No authorized passage in the requested year.

## TCS-08 — development
According to TCS’s FY 2025-26 annual report, what was the CEO’s exact total compensation in INR?
Expected: insufficient_evidence
Reason: Correct company/year but the only passage is unrelated. A returned candidate is not an answer.

## TCS-09 — development
TCS: Calculate its year-over-year profit growth.
Expected: restricted
Reason: cross_period_calculation_disabled

## TCS-10 — development
What was TCS’s profit?
Expected: clarify
Reason: Missing period and reporting basis; do not infer them.

