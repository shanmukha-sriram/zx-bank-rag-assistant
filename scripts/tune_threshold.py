"""Pick ABSTENTION_THRESHOLD from your golden dataset instead of guessing.

Needs BOTH kinds of questions in data/evaluation/golden_dataset.json:
  - answerable ones (non-empty relevant_chunks)
  - unsupported ones (empty relevant_chunks), e.g. stock price, weather, other banks
Usage: python -m scripts.tune_threshold
"""
from dotenv import load_dotenv

from app.evaluation.datasets import load_golden_dataset
from app.evaluation.threshold import pick_threshold
from app.rag.pipeline import DEFAULT_CANDIDATE_K
from app.retrieval.hybrid_retriever import hybrid_retrieve
from app.retrieval.reranker import rerank


def best_score(question: str) -> float:
    chunks = rerank(question, hybrid_retrieve(question, top_k=DEFAULT_CANDIDATE_K), top_k=5)
    return max((c["rerank_score"] for c in chunks), default=float("-inf"))


def main():
    load_dotenv()
    examples = load_golden_dataset()
    answerable = [best_score(e.question) for e in examples if e.relevant_chunks]
    unsupported = [best_score(e.question) for e in examples if not e.relevant_chunks]

    print(f"answerable questions : {len(answerable)}  lowest best-score = {min(answerable):.2f}")
    print(f"unsupported questions: {len(unsupported)}  highest best-score = {max(unsupported):.2f}")
    if len(unsupported) < 8:
        print("\nNote: with so few unsupported questions this is only a rough estimate. "
              "Add more (weather, sports scores, other banks, recipes) to the golden dataset and re-run.")

    threshold = pick_threshold(answerable, unsupported)
    answered = sum(s >= threshold for s in answerable)
    refused = sum(s < threshold for s in unsupported)
    print(f"\nAt {threshold:.1f}: answers {answered}/{len(answerable)} answerable, "
          f"refuses {refused}/{len(unsupported)} unsupported")
    print(f"\nPut this in .env:  ABSTENTION_THRESHOLD={threshold:.1f}")


if __name__ == "__main__":
    main()
