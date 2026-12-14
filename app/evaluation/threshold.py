from itertools import pairwise


def pick_threshold(answerable_scores: list[float], unsupported_scores: list[float]) -> float:
    """Pick the abstention threshold that best separates the two groups.

    answerable_scores: best rerank score for questions the corpus CAN answer
    unsupported_scores: best rerank score for questions it CANNOT answer
    Score of a threshold = share of answerable questions answered + share of
    unsupported questions refused. Ties go to the lower threshold (answer more).
    """
    if not answerable_scores or not unsupported_scores:
        raise ValueError("Need both answerable and unsupported examples to tune a threshold.")

    scores = sorted(set(answerable_scores + unsupported_scores))
    candidates = [scores[0] - 1.0] + [(a + b) / 2 for a, b in pairwise(scores)]

    def quality(t: float) -> float:
        answered = sum(s >= t for s in answerable_scores) / len(answerable_scores)
        refused = sum(s < t for s in unsupported_scores) / len(unsupported_scores)
        return answered + refused

    return max(candidates, key=lambda t: (quality(t), -t))
