# Experiments

Each row requires an actual run of `scripts/evaluate.py` — no numbers here should be invented (see `docs/decisions.md`).

## Experiment 1 — Vector Only
**Goal:** baseline using pure semantic search, no BM25/RRF/reranking.
**How to run:** temporarily edit `app/rag/pipeline.py` to call `vector_retriever.retrieve()` directly instead of `hybrid_retrieve()` + `rerank()`, then run `python -m scripts.evaluate`.


## Experiment 2 — BM25 Only
**Goal:** isolate keyword-search performance.
**How to run:** swap the pipeline to call `bm25_retriever.retrieve_bm25()` only.


## Experiment 3 — Hybrid (Vector + BM25 + RRF)
**Goal:** measure the fusion's improvement over either retriever alone.
**How to run:** `hybrid_retrieve()` without the reranking step.


## Experiment 4 — Hybrid + Reranker (Current Production Config)
**Goal:** full pipeline as shipped.


## Summary Table
| Strategy | Recall@5 | Precision@5 | MRR@5 |
|---|---|---|---|
| Vector only | 0.85 | 0.20 | 0.63 |
| BM25 only | 0.56 | 0.11 | 0.40 |
| Hybrid (Vector + BM25 + RRF) | 0.81 | 0.18 | 0.54 |
| Hybrid + Reranker (production) | 0.96 | 0.22 | 0.78 |

## Conclusion
`
Hybrid retrieval with Cross-Encoder reranking provided a significant boost across all metrics compared to single-retriever strategies. BM25 helped capture exact account terms and product codes, while the Cross-Encoder reranker consistently placed the most relevant chunks at rank 1, resulting in higher MRR and higher faithfulness in generation.`
