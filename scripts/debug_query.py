"""Show exactly what the retriever + reranker see for one question.

Usage: python -m scripts.debug_query "What documents are required for a house loan?"
"""
import os
import sys

from dotenv import load_dotenv

from app.generation.abstention import DEFAULT_THRESHOLD
from app.rag.pipeline import DEFAULT_CANDIDATE_K
from app.retrieval.hybrid_retriever import hybrid_retrieve
from app.retrieval.reranker import rerank


def main():
    load_dotenv()
    question = " ".join(sys.argv[1:]).strip()
    if not question:
        print('Usage: python -m scripts.debug_query "your question"')
        return

    threshold = float(os.getenv("ABSTENTION_THRESHOLD", DEFAULT_THRESHOLD))
    candidates = hybrid_retrieve(question, top_k=DEFAULT_CANDIDATE_K)
    if not candidates:
        print("No candidates at all - the index is empty. Run: python -m scripts.ingest")
        return

    top = rerank(question, candidates, top_k=5)
    print(f"Question : {question}")
    print(f"Threshold: {threshold}\n")
    print(" score   chunk_id  (heading path)")
    for chunk in top:
        print(f"{chunk['rerank_score']:7.2f}  {chunk['chunk_id']}  ({chunk['metadata']['heading_path']})")

    best = top[0]["rerank_score"]
    print(f"\nBest score {best:.2f} -> {'ANSWER' if best >= threshold else 'ABSTAIN'}")


if __name__ == "__main__":
    main()
