# Step 29B.1 — TCS source resolution

13 missing TCS slots. Eight indexed official PDF candidates and five archive selections. No new files downloaded or verified. TCS terms permit limited personal non-commercial viewing/download, restrict modification and public/commercial reuse and redistribution. Review terms and download only if applicable conditions are satisfied; retain copyright notices and stop if blocked. Automated acquisition, extraction/indexing, cloud/API transfer and public demo rights are not cleared. Obtain clarification or use a suitably licensed alternative before further use. Existing pilot files remain local.

Save the original PDF to the exact project-relative path. For archive slots select the complete Ind AS consolidated and standalone financial results for the indicated quarter, not a press release, announcement, fact sheet or USD IFRS file. Record actual download URL in data/tcs_acquisition_candidates_v1.csv. Do not overwrite FY2025-26 annual and Q4 pilot PDFs. Run python src/audit_corpus_inventory.py after saving. Audit checks readability and duplicates, not identity or permissions. Its original manifest candidate counts do not incorporate this separate register. If all 13 succeed: TCS 15 readable, overall 23 readable, 52 missing.

Terms: https://www.tcs.com/who-we-are/legal/legal-disclaimer

- TCS-2023-24-FY-AR: https://www.tcs.com/content/dam/tcs/investor-relations/financial-statements/2023-24/ar/annual-report-2023-2024.pdf
  - Save to `data/raw/TCS/2023-24/annual_reports/TCS-2023-24-FY-AR.pdf`.
- TCS-2023-24-Q1-QR: https://www.tcs.com/content/dam/tcs/pdf/discover-tcs/investor-relations/corporate-actions/2023-24/financial-results-quarter-ended-june-30-interim-dividend.pdf
  - Save to `data/raw/TCS/2023-24/quarterly_results/TCS-2023-24-Q1-QR.pdf`.
- TCS-2023-24-Q2-QR: https://www.tcs.com/investor-relations/financial-statements
  - Save to `data/raw/TCS/2023-24/quarterly_results/TCS-2023-24-Q2-QR.pdf`.
- TCS-2023-24-Q3-QR: https://www.tcs.com/investor-relations/financial-statements
  - Save to `data/raw/TCS/2023-24/quarterly_results/TCS-2023-24-Q3-QR.pdf`.
- TCS-2023-24-Q4-QR: https://www.tcs.com/content/dam/tcs/investor-relations/financial-statements/2023-24/q4/IND%20AS/Consolidated%20and%20Standalone.pdf
  - Save to `data/raw/TCS/2023-24/quarterly_results/TCS-2023-24-Q4-QR.pdf`.
- TCS-2024-25-FY-AR: https://www.tcs.com/content/dam/tcs/investor-relations/financial-statements/2024-25/ar/annual-report-2024-2025.pdf
  - Save to `data/raw/TCS/2024-25/annual_reports/TCS-2024-25-FY-AR.pdf`.
- TCS-2024-25-Q1-QR: https://www.tcs.com/investor-relations/financial-statements
  - Save to `data/raw/TCS/2024-25/quarterly_results/TCS-2024-25-Q1-QR.pdf`.
- TCS-2024-25-Q2-QR: https://www.tcs.com/investor-relations/financial-statements
  - Save to `data/raw/TCS/2024-25/quarterly_results/TCS-2024-25-Q2-QR.pdf`.
- TCS-2024-25-Q3-QR: https://www.tcs.com/investor-relations/financial-statements
  - Save to `data/raw/TCS/2024-25/quarterly_results/TCS-2024-25-Q3-QR.pdf`.
- TCS-2024-25-Q4-QR: https://www.tcs.com/content/dam/tcs/pdf/discover-tcs/investor-relations/corporate-actions/2024-25/financial-results-quarter-ended-mar-31-2025.pdf
  - Save to `data/raw/TCS/2024-25/quarterly_results/TCS-2024-25-Q4-QR.pdf`.
- TCS-2025-26-Q1-QR: https://www.tcs.com/content/dam/tcs/pdf/discover-tcs/investor-relations/corporate-actions/2025-26/financial-results-qe-jun-30-2025.pdf
  - Save to `data/raw/TCS/2025-26/quarterly_results/TCS-2025-26-Q1-QR.pdf`.
- TCS-2025-26-Q2-QR: https://www.tcs.com/content/dam/tcs/pdf/discover-tcs/investor-relations/corporate-actions/2025-26/financial-results-qe-sept-30-2025.pdf
  - Save to `data/raw/TCS/2025-26/quarterly_results/TCS-2025-26-Q2-QR.pdf`.
- TCS-2025-26-Q3-QR: https://www.tcs.com/content/dam/tcs/pdf/discover-tcs/investor-relations/corporate-actions/2025-26/financial-results-qr-dec-31-2025.pdf
  - Save to `data/raw/TCS/2025-26/quarterly_results/TCS-2025-26-Q3-QR.pdf`.
