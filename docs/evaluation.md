# Evaluation

## Golden Dataset
`data/evaluation/golden_dataset.json` — hand-authored question/answer pairs referencing real chunk IDs (via `scripts/list_chunks.py`), covering descriptive, procedural, comparative, boolean, and temporal question types, plus deliberately unsupported questions (empty `relevant_chunks`) to test abstention.

Current size: 22 questions (9 answerable, 13 unsupported — target 50–200, growing over time)

## Retrieval Metrics — `app/evaluation/retrieval_metrics.py`
- **Recall@K** — did a truly relevant chunk make it into the top K retrieved?
- **Precision@K** — of the K retrieved chunks, how many were actually relevant?
- **MRR** — how high up did the first relevant chunk rank?

## Generation Metrics — `app/evaluation/generation_metrics.py`
Custom LLM-as-judge scoring (not RAGAS — see `docs/decisions.md` for why):
- **Faithfulness** — does the answer only make claims the context actually supports?
- **Answer Relevance** — does the answer actually address the question asked?

## Abstention Accuracy
For golden-set questions with no relevant chunks (deliberately unsupported), we measure whether the system correctly abstained rather than hallucinating an answer.

## Current Baseline
Output of `python -m scripts.evaluate`. Replace with your real numbers and update whenever the pipeline changes meaningfully:

```json
{
  "num_answerable_examples": 9,
  "num_unsupported_examples": 13,
  "recall_at_k": 0.9629629629629629,
  "precision_at_k": 0.2222222222222222,
  "mrr": 0.7777777777777778,
  "faithfulness": 0.8888888888888888,
  "avg_answer_relevance": 0.9611111111111111,
  "abstention_accuracy": 0.9230769230769231
}