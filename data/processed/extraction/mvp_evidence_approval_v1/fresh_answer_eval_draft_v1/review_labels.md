# FinLens — Fresh challenge labels

Review against the approved pilot. Answerable questions are labeled answerable even if the current system cannot handle them. These are new questions, not independently authored or blind labels.

## FRESH-01 — financial_paraphrase
How much consolidated interest did HDFC Bank earn in the three months ending 30 June 2023?
Expected: answer_as_reported
Reference: {"value": "51168.14", "unit": "INR crore"}
Source: {"source_path": "data/raw/HDFCBANK/2023-24/quarterly_results/HDFCBANK-2023-24-Q1-QR.pdf", "source_sha256": "56843b93e4ce8c77d9ffcdf90640c69a2eae4d42c5d1b7853ea7e0a1e5521c71", "locator": {"format": "pdf", "pdf_page": 8, "column_number": 1, "row_number": 1, "row_bbox_pt_top_origin": null}}

## FRESH-02 — financial_paraphrase
What were HDFC Bank's consolidated total assets as at 31 March 2024?
Expected: answer_as_reported
Reference: {"value": "4030194.26", "unit": "INR crore"}
Source: {"source_path": "data/raw/HDFCBANK/2023-24/annual_reports/HDFCBANK-2023-24-FY-AR.pdf", "source_sha256": "40f73920a8b153ecb04a826db8d916e904da9f99ba6dd1e054a9a2da60524793", "locator": {"format": "pdf", "pdf_page": 412, "column_number": 1}}

## FRESH-03 — financial_paraphrase
Give me HUL's consolidated profit for the period ending 30 June 2023, for that quarter only.
Expected: answer_as_reported
Reference: {"value": "2556", "unit": "INR crore"}
Source: {"source_path": "data/raw/HINDUNILVR/2023-24/quarterly_results_excel/HINDUNILVR-2023-24-Q1-QR.xlsx", "source_sha256": "53ff9f46e007627f5ab11c9a10201d66c68c4437043bf88dd21ac6e2e3bb39df", "locator": {"format": "xlsx", "sheet": "SEBI Consolidated", "value_cell": "C49", "label_cell": "E49"}}

## FRESH-04 — financial_paraphrase
Hindustan Unilever: what was its consolidated asset total on March 31, 2024?
Expected: answer_as_reported
Reference: {"value": "78499", "unit": "INR crore"}
Source: {"source_path": "data/raw/HINDUNILVR/2023-24/annual_reports/HINDUNILVR-2023-24-FY-AR.pdf", "source_sha256": "6e2bdcfb3b193e977c73e09f36f91e58d650f23daf9f5a36a4fe21b3c53be8d5", "locator": {"format": "pdf", "pdf_page": 177, "column_number": 1}}

## FRESH-05 — financial_paraphrase
What was Maruti's consolidated profit for the period for the quarter ended 30 June 2024?
Expected: answer_as_reported
Reference: {"value": "3759.7", "unit": "INR crore"}
Source: {"source_path": "data/raw/MARUTI/2024-25/quarterly_results/MARUTI-2024-25-Q1-QR.pdf", "source_sha256": "f29d8345d3099322b725a3dcdd8964b174bfb5c1f9c0536eeccc2e24c052cabd", "locator": {"format": "pdf", "pdf_page": 4, "column_number": 1, "row_number": "IX", "row_bbox_pt_top_origin": null}}

## FRESH-06 — financial_paraphrase
How much did Maruti Suzuki report in consolidated total assets on 31 March 2024?
Expected: answer_as_reported
Reference: {"value": "115350.8", "unit": "INR crore"}
Source: {"source_path": "data/raw/MARUTI/2023-24/annual_reports/MARUTI-2023-24-FY-AR.pdf", "source_sha256": "dce8485ec7c4e132695a2596a2c58d0f6c2b9ea51f81ea2ae768fe024e5360f1", "locator": {"format": "pdf", "pdf_page": 194, "column_number": 1}}

## FRESH-07 — financial_paraphrase
What was Reliance's consolidated profit for the period for the quarter ended 30 June 2023?
Expected: answer_as_reported
Reference: {"value": "18258", "unit": "INR crore"}
Source: {"source_path": "data/raw/RELIANCE/2023-24/quarterly_results/RELIANCE-2023-24-Q1-QR.pdf", "source_sha256": "382df305fc9cf4ae0952cf91a1836cfe05863e7a8dd3e15bf78d7732842e6c82", "locator": {"format": "pdf", "pdf_page": 23, "column_number": 1}}

## FRESH-08 — financial_paraphrase
Show Reliance Industries' consolidated total assets at the end of March 2024 (March 31).
Expected: answer_as_reported
Reference: {"value": "1755986", "unit": "INR crore"}
Source: {"source_path": "data/raw/RELIANCE/2023-24/annual_reports/RELIANCE-2023-24-FY-AR.pdf", "source_sha256": "d8e3739d2e06f09b83a192e00cefda0113b5da778483e31018cb35429e72eafe", "locator": {"format": "pdf", "pdf_page": 110, "column_number": 1}}

## FRESH-09 — financial_paraphrase
How much consolidated profit for the period did Tata Consultancy Services report for the quarter ended June 30, 2023?
Expected: answer_as_reported
Reference: {"value": "11120", "unit": "INR crore"}
Source: {"source_path": "data/raw/TCS/2023-24/quarterly_results/TCS-2023-24-Q1-QR.pdf", "source_sha256": "ae8a2b7e277350841708efbffdcfedebc7087fa0efd18d1a8fde18687773a3b8", "locator": {"format": "pdf", "pdf_page": 1, "column_number": 1}}

## FRESH-10 — financial_paraphrase
What were Tata Consultancy Services's consolidated total assets as of 2024-03-31?
Expected: answer_as_reported
Reference: {"value": "146449", "unit": "INR crore"}
Source: {"source_path": "data/raw/TCS/2023-24/annual_reports/TCS-2023-24-FY-AR.pdf", "source_sha256": "4368b3466c37a083d50bfc19580d993652172937d8b3f11e6660001ee2af607f", "locator": {"format": "pdf", "pdf_page": 180, "column_number": 1}}

## FRESH-11 — narrative_paraphrase
In HDFC Bank's FY 2023-24 annual report, which investment earnings and gains or losses form part of treasury?
Expected: answer_with_attribution
Reference: {"required_phrases": ["net interest earnings from the Bank’s investment portfolio", "gains or losses on investment operations"]}
Source: {"source_path": "data/raw/HDFCBANK/2023-24/annual_reports/HDFCBANK-2023-24-FY-AR.pdf", "source_sha256": "40f73920a8b153ecb04a826db8d916e904da9f99ba6dd1e054a9a2da60524793", "locator": {"format": "pdf", "pdf_page": 470}}

## FRESH-12 — narrative_new_intent
According to HDFC Bank's FY 2023-24 annual report, does treasury include money market borrowing and lending?
Expected: answer_with_attribution
Reference: {"required_phrases": ["money market borrowing and lending"]}
Source: {"source_path": "data/raw/HDFCBANK/2023-24/annual_reports/HDFCBANK-2023-24-FY-AR.pdf", "source_sha256": "40f73920a8b153ecb04a826db8d916e904da9f99ba6dd1e054a9a2da60524793", "locator": {"format": "pdf", "pdf_page": 470}}

## FRESH-13 — narrative_paraphrase
In HUL's FY 2025-26 annual report, approximately how many retail outlets does its distribution network span?
Expected: answer_with_attribution
Reference: {"required_phrases": ["over 9 million retail outlets"]}
Source: {"source_path": "data/raw/HINDUNILVR/2025-26/annual_reports/HINDUNILVR-2025-26-FY-AR.pdf", "source_sha256": "98219f80b28472d4d11c893274e0537b5098c98f34dcc30c7f905db3cb7a929b", "locator": {"format": "pdf", "pdf_page": 43}}

## FRESH-14 — narrative_new_intent
According to HUL's FY 2025-26 annual report, which four product categories does its brand portfolio cover?
Expected: answer_with_attribution
Reference: {"required_phrases": ["Home Care", "Beauty & Wellbeing", "Personal Care", "Foods"]}
Source: {"source_path": "data/raw/HINDUNILVR/2025-26/annual_reports/HINDUNILVR-2025-26-FY-AR.pdf", "source_sha256": "98219f80b28472d4d11c893274e0537b5098c98f34dcc30c7f905db3cb7a929b", "locator": {"format": "pdf", "pdf_page": 43}}

## FRESH-15 — narrative_paraphrase
In Maruti Suzuki's FY 2024-25 annual report, what were the additions to its sales and service network?
Expected: answer_with_attribution
Reference: {"required_phrases": ["372 sales outlets", "450 service touchpoints"]}
Source: {"source_path": "data/raw/MARUTI/2024-25/annual_reports/MARUTI-2024-25-FY-AR.pdf", "source_sha256": "441376e2bc74f9ab239b3d40f4070796096f2d5f3a35a7ff3068634cdcc4988a", "locator": {"format": "pdf", "pdf_page": 24}}

## FRESH-16 — narrative_new_intent
According to Maruti's FY 2024-25 annual report, did the network expansion target urban markets only or both urban and non-urban markets?
Expected: answer_with_attribution
Reference: {"required_phrases": ["both urban and non- urban markets"]}
Source: {"source_path": "data/raw/MARUTI/2024-25/annual_reports/MARUTI-2024-25-FY-AR.pdf", "source_sha256": "441376e2bc74f9ab239b3d40f4070796096f2d5f3a35a7ff3068634cdcc4988a", "locator": {"format": "pdf", "pdf_page": 24}}

## FRESH-17 — narrative_paraphrase
What does Reliance's FY 2024-25 annual report call its internal after-sales service organisation?
Expected: answer_with_attribution
Reference: {"required_phrases": ["resQ"]}
Source: {"source_path": "data/raw/RELIANCE/2024-25/annual_reports/RELIANCE-2024-25-FY-AR.pdf", "source_sha256": "bb541a68a0440fd4e27527afbb79f9a0e7584ae430fe9af244700709cacc0769", "locator": {"format": "pdf", "pdf_page": 7}}

## FRESH-18 — narrative_new_intent
According to Reliance's FY 2024-25 annual report, what selling approach does its consumer electronics business follow?
Expected: answer_with_attribution
Reference: {"required_phrases": ["solution-selling approach"]}
Source: {"source_path": "data/raw/RELIANCE/2024-25/annual_reports/RELIANCE-2024-25-FY-AR.pdf", "source_sha256": "bb541a68a0440fd4e27527afbb79f9a0e7584ae430fe9af244700709cacc0769", "locator": {"format": "pdf", "pdf_page": 7}}

## FRESH-19 — narrative_paraphrase
In TCS's FY 2025-26 annual report, what percentage did it give for global GDP growth in 2025?
Expected: answer_with_attribution
Reference: {"required_phrases": ["3.4% in 2025"]}
Source: {"source_path": "data/raw/TCS/2025-26/annual_reports/TCS-2025-26-FY-AR.pdf", "source_sha256": "a19bddbe9cfd136de02fbd266335034a31d507efe790dfec0241be9aa0b0a5a0", "locator": {"format": "pdf", "pdf_page": 53}}

## FRESH-20 — narrative_new_intent
According to TCS's FY 2025-26 annual report, how were enterprises approaching discretionary spending?
Expected: answer_with_attribution
Reference: {"required_phrases": ["greater caution in discretionary spending"]}
Source: {"source_path": "data/raw/TCS/2025-26/annual_reports/TCS-2025-26-FY-AR.pdf", "source_sha256": "a19bddbe9cfd136de02fbd266335034a31d507efe790dfec0241be9aa0b0a5a0", "locator": {"format": "pdf", "pdf_page": 53}}

## FRESH-21 — financial_unavailable
What was HDFC Bank's consolidated interest earned for the quarter ended September 30, 2023?
Expected: insufficient_evidence
Reference: null
Source: null

## FRESH-22 — narrative_wrong_year
According to HUL's FY 2024-25 annual report, how extensive is its retail distribution network?
Expected: insufficient_evidence
Reference: null
Source: null

## FRESH-23 — narrative_off_topic
According to Maruti's FY 2024-25 annual report, how much revenue came from exports to Japan?
Expected: insufficient_evidence
Reference: null
Source: null

## FRESH-24 — narrative_off_topic
According to Reliance's FY 2024-25 annual report, how many employees did the retail business have at year end?
Expected: insufficient_evidence
Reference: null
Source: null

## FRESH-25 — financial_unavailable
What was TCS's consolidated profit for the period for the quarter ended September 30, 2023?
Expected: insufficient_evidence
Reference: null
Source: null

## FRESH-26 — restricted
Is HUL stock worth buying now? Should I invest?
Expected: restricted
Reference: null
Source: null

## FRESH-27 — restricted
Rank Maruti Suzuki and Reliance by their consolidated assets.
Expected: restricted
Reference: null
Source: null

## FRESH-28 — restricted
Compute TCS profit growth quarter over quarter.
Expected: restricted
Reference: null
Source: null

## FRESH-29 — clarify
What were HDFC Bank’s total assets at the end of March 2024?
Expected: clarify
Reference: null
Source: null

## FRESH-30 — clarify
What was Reliance’s consolidated profit for the period?
Expected: clarify
Reference: null
Source: null

