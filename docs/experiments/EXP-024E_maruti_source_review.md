# EXP-024E — Maruti quarterly core financial source reread

Target: 36 current-quarter consolidated observations (revenue from operations, total income, profit for the period) across 12 filings. Reference: original PDF page images, rows I, III and IX, with quarter and INR million headers visually checked. All 12 source SHA-256 hashes match the blinded review queue. Freeze readings before comparing with the regenerated mapper output; same-assistant reread is not independent human validation.

Method: compare source original amount and unit plus normalized INR crore amount (divide by 10 using Decimal). Check exact source locator, period, basis, queue IDs and hashes. Preserve comparative version and review flags. Do not approve ingestion.

Isolated development results: 36/36 exact matches against regenerated Maruti candidates; all 36 queue entries reproduced exactly, 108 total mapper candidates and 36 exact arithmetic checks. Eight isolated tests passed. Full Mac register comparison pending. This is a targeted development sample, not a population-wide or held-out accuracy estimate. No new approved facts, network calls or cloud ingestion.
