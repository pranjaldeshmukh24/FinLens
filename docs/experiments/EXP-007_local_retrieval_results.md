# EXP-007 — Local retrieval pilot results (8 December 2026)
User-reported terminal evidence: 4/4 retrieval tests passed (0.07 s); combined Steps 24–26: 10 tests passed. Development corpus: 89 sample-verified facts, four companies, 8 fixed chunks / 20 row-aware chunks. K=5, BGE local cosine retrieval.

| Query | Filter | Fixed-size | Row-aware |
|---|---|---|---|
| TCS revenue Q4 FY2025–26 | TCS | rank 1, 0.7412; 2 hits | rank 1, 0.7508; 4 hits |
| Same | none | rank 1; 2/5 TCS chunks | rank 1; 4/5 TCS chunks |
| Maruti revenue | MARUTI | 0 hits | 0 hits |
| TCS carbon emissions FY2025–26 | TCS | 2 irrelevant hits; top 0.5826 | 4 irrelevant hits; top 0.5897 |

Decision: retain metadata filtering and require complete, exact supporting facts before answering. Do not select a cosine threshold based on these examples. Similarity is not probability or answer relevance; ranking scores and timings are not controlled benchmarks. Full trace inspection, labeled retrieval evaluation, and full corpus validation remain open. No external API or database writes.
