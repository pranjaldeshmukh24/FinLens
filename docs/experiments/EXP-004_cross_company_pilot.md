# EXP-004 — Cross-company layout pilot

Status: development pilot, not ingestion-approved.

Hypothesis: a configurable coordinate-based engine can recover selected rows from additional financial report layouts. Scope: the exact five quarterly PDFs, fingerprint locked, selected pages only. V4 adds HDFC consolidated page 9 and Reliance consolidated page 11; Maruti consolidated page 5 is quarantined because its embedded text is severely corrupted. V1–V3 remain unchanged.

V3 user execution: TCS 110 numeric candidate rows (14 flagged), HUL 73 (27 flagged). These are flag counts, not accuracy.

V4 local test (pdfplumber 0.11.9): HDFC 30 and Reliance 36 numeric candidate lines; some Reliance lines duplicate values due to wrapped labels. V4 flags adjacent identical value arrays and numeric rows followed by text-only lines conservatively. Some flags are false alarms; some errors can remain unflagged. Maruti produces no numeric candidates. These are counts of candidate lines, not distinct validated metrics. Three selected HDFC and five selected Reliance rows matched source values in column order. This development check is not independent or corpus-wide accuracy. No approval or database writes.

Decision: time-box PDF tuning. Prefer official structured sources where permitted. For the first usable knowledge base, manually verify a limited set of financial facts, with ticker, exact metric, period type and dates, reporting basis, currency, unit, source locator, rights and review status. Keep unsupported data quarantined. Before expanding, evaluate held-out reports and separate extraction quality from RAG quality.

Limitations: no automatic template discovery, full hierarchy reconstruction, general wrapped-label handling, guaranteed duplicate removal, or full unit assignment. Source usage rights pending. Maruti needs a cleaner official source or visual review. No external API costs.
