# EXP-007 — Local retrieval pilot

Goal: establish a repeatable exact cosine-search baseline for the two Step 24 chunk variants using identical BGE query embeddings, top-K and optional explicit company filter. No cloud services. Development evidence only; no retrieval quality claims until labeled evaluation.

Input: 89 sample-verified facts, 20 source rows, four companies; 8 fixed-size chunks and 20 row-aware chunks. Step 25: 28 normalized 384-dimensional vectors; six local tests passed. Single-run encoding times: 0.7139 s fixed-size and 0.4291 s row-aware; order/warm-up and length confounded, not a latency benchmark.

Procedure: run the same question on both indexes without a filter; then repeat with explicit ticker. Inspect ranks, similarity, source page and complete versus partial fact IDs. Keep full trace local. Top-K is capped at available matching chunks. Empty retrieval is not evidence that no such financial fact exists. Do not treat cosine score as a probability or generate an answer from partial facts. For evaluation use independently labeled relevant fact IDs, not chunk counts; control for retrieved token budget and evaluate multiple K values. Record recall, rank, latency and answer correctness later. Results pending Mac execution. Maruti quarantined; corpus expansion and rights review remain open.
