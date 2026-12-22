# Measured evaluation — checkpoint 02

The included scripts were executed on the 180 synthetic scenarios and 10 fictional candidate profiles. Relevance judgments are author-defined role-title/domain labels (0–3) independent of the compatibility scorer, not human-annotated. All 180 records are judged for each profile, so Recall@10 has a known denominator. Relevance threshold is 2. MRR uses the first relevant result among up to 60 retrieved records; nDCG uses graded labels at 10. Queries explicitly include the desired role and skills, and related postings share templates. This design is likely easier than real-world retrieval, so metrics are not evidence of hiring accuracy.

| Method | P@5 | P@10 | Recall@10 | MRR | nDCG@10 |
|---|---:|---:|---:|---:|---:|
| Keyword/BM25 | 1.000 | 0.840 | 0.622222 | 1.000 | 0.958472 |
| Keyword retrieval + deterministic compatibility reranking | 1.000 | 0.760 | 0.566667 | 1.000 | 0.930786 |
| Semantic only | Not executed | — | — | — | — |
| Hybrid | Not executed | — | — | — | — |

Compatibility reranking did not improve this benchmark. It reduced nDCG@10 and P@10; do not claim superiority. The score aims to measure requirement coverage, which differs from the title-based relevance labels. Next evaluation should use genuine job data, independently reviewed relevance labels, and investigate ranking tradeoffs.

No sentence-transformer weights or persistent vector index were available. Semantic and hybrid results are intentionally marked not executed in JSON. Run `python -m scripts.build_index` locally before evaluation. No fabricated metrics.
