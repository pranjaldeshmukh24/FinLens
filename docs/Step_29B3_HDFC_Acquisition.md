# Step 29B.3 — HDFC Bank acquisition

As of 2026-12-09: 23/75 readable PDFs locally, 52 missing; HDFC Bank 2/15, HUL 2/15 (deferred), TCS 15/15. No identity or rights clearance. The HUL browser import found no staged files.

## Source register
Ten direct candidate URLs, including one historical annual report candidate retained from the original manifest. The FY26 annual report uses the indexed Telugu-site path for an English PDF; no guessed canonical link. Q1 FY25 is a corrected exchange submission on the bank's own site. Three unresolved full quarterly results: FY25 Q3, FY26 Q2 and Q3. No press release substitution. Candidate URLs are not live verified here.

Official archives: https://www.hdfc.bank.in/about-us/investor-relations/financial-results and https://www.hdfc.bank.in/about-us/investor-relations/annual-reports
Terms: https://www.hdfc.bank.in/useful-links/website-usage-terms — personal noncommercial download exception; database inclusion, derivatives, transmission and publication restricted. No automatic extraction, indexing, LLM transmission or public use clearance. Confirm terms permit the intended personal downloads and automated access before running live. robots.txt could not be verified in authoring environment; runtime fails closed if unavailable/invalid/disallowed. No redirects, no access bypass, stop on HTTP 401/403/429. No live download tested. If blocked, defer and review permitted alternatives. Keep original manifest intact.

## Commands
`python -m pytest tests/ -q` (three additional candidate/URL tests; full suite expected 102 including unconfirmed HUL fallback tests)

`python src/download_hdfc_reports.py` (dry run, no network)

`python src/download_hdfc_reports.py --download --personal-use-confirmed` (only after confirming applicable permissions)

`python src/audit_corpus_inventory.py`

Expected maximum 33/75 if all ten succeed, HDFC Bank 12/15. Audit verifies PDF readability, not correct reporting period/basis or rights. Log in data/processed/acquisition/hdfc_<UTC timestamp>.json. Preserve merger comparability warning and corrected filing provenance. No database or cloud writes.
