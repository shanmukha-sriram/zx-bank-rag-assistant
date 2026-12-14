"""Measure the four retrieval strategies on the golden dataset, for docs/experiments.md.

No LLM calls (retrieval metrics only), so it is fast and free.
Usage: python -m scripts.run_experiments
"""
from dotenv import load_dotenv

from app.evaluation.datasets import load_golden_dataset
from app.evaluation.retrieval_metrics import (
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from app.rag.pipeline import DEFAULT_CANDIDATE_K
from app.retrieval.bm25_retriever import retrieve_bm25
from app.retrieval.hybrid_retriever import hybrid_retrieve
from app.retrieval.reranker import rerank
from app.retrieval.vector_retriever import retrieve as vector_retrieve

K = 5

STRATEGIES = {
    "Vector only": lambda q: vector_retrieve(q, top_k=K),
    "BM25 only": lambda q: retrieve_bm25(q, top_k=K),
    "Hybrid (Vector + BM25 + RRF)": lambda q: hybrid_retrieve(q, top_k=DEFAULT_CANDIDATE_K)[:K],
    "Hybrid + Reranker (production)": lambda q: rerank(q, hybrid_retrieve(q, top_k=DEFAULT_CANDIDATE_K), top_k=K),
}


def main():
    load_dotenv()
    examples = [e for e in load_golden_dataset() if e.relevant_chunks]
    print(f"Answerable golden questions: {len(examples)}   (top-{K} results per strategy)\n")
    print(f"| Strategy | Recall@{K} | Precision@{K} | MRR@{K} |")
    print("|---|---|---|---|")

    for name, search in STRATEGIES.items():
        recalls, precisions, rrs = [], [], []
        for ex in examples:
            ids = [c["chunk_id"] for c in search(ex.question)]
            recalls.append(recall_at_k(ids, ex.relevant_chunks))
            precisions.append(precision_at_k(ids, ex.relevant_chunks))
            rrs.append(reciprocal_rank(ids, ex.relevant_chunks))
        n = len(examples)
        print(f"| {name} | {sum(recalls) / n:.2f} | {sum(precisions) / n:.2f} | {sum(rrs) / n:.2f} |")


if __name__ == "__main__":
    main()
