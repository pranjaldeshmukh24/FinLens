# EXP-006 — Fixed-size vs financial row-aware chunking

Status: planned retrieval evaluation; chunk generation pilot.

Hypothesis: preserving a financial row and its comparative periods will improve retrieval of complete evidence relative to fixed-size chunking. Smaller row chunks may lose wider context or require more retrieval results.

Input: same local sample-verified V4 financial facts for both strategies (expected 89 facts, 20 source rows, four companies); not the full corpus. Rights pending; no cloud ingestion or external API calls. Exclude Maruti and unverified rows. This is serialized structured data, not a raw-PDF-text chunking benchmark.

A: serialize each document's facts in source order; fixed BGE token windows with ~10% overlap. B: group the same serialized facts by source benchmark row, split only between facts if over budget. Both use the cached BGE tokenizer and a 512 total-token cap. Keep source references, complete/partial fact IDs and versioned chunk IDs. Embed only `text`, never reference IDs or benchmark labels. No automatic financial approval.

Structural checks: max tokens <=512, all facts touched, row-aware complete fact coverage 100%; record number of chunks, incomplete boundaries and token counts. These do not measure retrieval performance.

Next: create independent question/evidence relevance labels, then compare Recall@K, MRR, complete evidence recall (especially comparisons), retrieved token budget, latency and answer correctness. Compare at same K and comparable token budgets; report document coverage limitations. Use separate held-out questions and broader verified data before making claims. Do not select winner from structural metrics alone.
