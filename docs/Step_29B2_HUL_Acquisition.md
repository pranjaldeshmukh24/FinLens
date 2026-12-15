# Step 29B.2 — HUL acquisition

Official archives (reviewed 2026-12-09):
- https://www.hul.co.in/investors/results-and-presentations/quarterly-results-and-webcasts/
- https://www.hul.co.in/investors/results-and-presentations/quarterly-results-and-webcasts/2/
- https://www.hul.co.in/investors/annual-reports-and-performance-highlights/annual-reports/annual-report-archives/
- https://www.hul.co.in/investors/annual-reports-and-performance-highlights/annual-reports/
- Terms: https://www.hul.co.in/legal/

The archive lists PDF and Excel results for all 12 target quarters. The program resolves links from exact quarter headings at runtime; it does not guess file URLs. The FY2025-26 annual report URL was indexed directly. Existing PDF files are validated and preserved. Excel companions are optional, stored in quarterly_results_excel, and excluded from the existing P0 audit count. No data are sent to a model or database. File validity is not proof of period, issuer, accounting basis, or usage rights. The website terms restrict reuse: review applicable terms and obtain any required permission before automation or processing; robots permission is not a license. If robots is unavailable, an access restriction occurs, or resolution is ambiguous, do not bypass it. Five fixture tests passed; network behavior was not tested here.

Commands from project root:

```bash
python -m pytest tests/ -q
python src/download_hul_reports.py --include-excel
python src/download_hul_reports.py --download --personal-use-confirmed --include-excel
python src/audit_corpus_inventory.py
```

Only run live acquisition if your use is permitted. Omit --include-excel to acquire only PDFs. Acquisition log: data/processed/acquisition/hul_v1.json. Do not commit raw documents or disclose file contents. The Excel extraction and provenance experiment will follow after permissions and identity checks.
