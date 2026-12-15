# EXP-006 — Chunking results (8 December 2026)

Development corpus: 89 sample-verified facts, 20 source rows, 4 companies. Local BGE tokenizer: 510 content tokens, 51 overlap, 512 maximum including special tokens.

| Metric | Fixed-size | Row-aware |
|---|---:|---:|
| Chunks | 8 | 20 |
| Facts complete at least once | 89/89 | 89/89 |
| Chunks with partial facts | 8/8 | 0/20 |
| Maximum tokens | 512 | 210 |

Evidence: user-provided terminal output. Underlying chunk JSON not independently inspected. Row-aware produced 2.5× as many chunks and eliminated partial-fact chunks in this pilot. This is not a retrieval accuracy result. No strategy selected yet; compare with same model and question set. Source usage rights remain pending; local only. Full corpus and Maruti remain deferred.
