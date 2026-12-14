import pytest

from app.core.exceptions import EmptyQueryError, GenerationError
from app.rag import pipeline

FAKE_CHUNK = {
    "chunk_id": "zx-house-loan-eligibility-00",
    "text": "Applicants must be 21 or older.",
    "metadata": {"source": "ZX Bank House Loan.md", "section": "Eligibility"},
    "rerank_score": 5.0,
}

HISTORY = [
    {"role": "user", "content": "Tell me about house loans"},
    {"role": "assistant", "content": "ZX Bank offers house loans. [1]"},
]

OPTIMIZER = "You are a search query optimizer."


def _no_retrieval(*args, **kwargs):
    raise AssertionError("retrieval must not run for small talk")


def _patch_retrieval(monkeypatch, seen=None):
    def fake_retrieve(q, top_k=20):
        if seen is not None:
            seen["query"] = q
        return [FAKE_CHUNK]

    monkeypatch.setattr(pipeline, "hybrid_retrieve", fake_retrieve)
    monkeypatch.setattr(pipeline, "rerank", lambda q, chunks, top_k=5: [FAKE_CHUNK])


def test_pipeline_returns_answer_with_sources(monkeypatch):
    monkeypatch.setattr(pipeline, "hybrid_retrieve", lambda q, top_k=20: [FAKE_CHUNK])
    monkeypatch.setattr(pipeline, "rerank", lambda q, chunks, top_k=5: [FAKE_CHUNK])
    monkeypatch.setattr(pipeline, "generate", lambda system, user: "Must be 21 or older. [1]")

    result = pipeline.answer_question("What are the eligibility requirements?")

    assert result["abstained"] is False
    assert result["sources"] == [{"source": "ZX Bank House Loan.md", "section": "Eligibility"}]


def test_pipeline_abstains_when_no_evidence(monkeypatch):
    monkeypatch.setattr(pipeline, "hybrid_retrieve", lambda q, top_k=20: [])
    monkeypatch.setattr(pipeline, "rerank", lambda q, chunks, top_k=5: [])

    result = pipeline.answer_question("What is ZX Bank's stock price tomorrow?")
    assert result["abstained"] is True


@pytest.mark.parametrize("greeting", ["hi", "Good morning", "goodevng", "hello", "thanks"])
def test_greetings_get_a_friendly_reply_without_retrieval(monkeypatch, greeting):
    monkeypatch.setattr(pipeline, "hybrid_retrieve", _no_retrieval)
    monkeypatch.setattr(pipeline, "rerank", _no_retrieval)

    result = pipeline.answer_question(greeting)

    assert result["abstained"] is False
    assert result["smalltalk"] is True
    assert result["sources"] == []


def test_greeting_in_the_middle_of_a_chat_is_not_turned_into_a_search(monkeypatch):
    monkeypatch.setattr(pipeline, "hybrid_retrieve", _no_retrieval)
    monkeypatch.setattr(pipeline, "rerank", _no_retrieval)
    monkeypatch.setattr(pipeline, "generate", _no_retrieval)

    result = pipeline.answer_question("hello", history=HISTORY)
    assert result["smalltalk"] is True


def test_greeting_prefix_is_removed_before_searching(monkeypatch):
    seen = {}
    _patch_retrieval(monkeypatch, seen)
    monkeypatch.setattr(pipeline, "generate", lambda system, user: "Must be 21. [1]")

    pipeline.answer_question("Hi, what are the house loan eligibility requirements?")
    assert seen["query"] == "what are the house loan eligibility requirements?"


def test_standalone_question_is_not_rewritten_with_old_chat_topic(monkeypatch):
    calls = []
    _patch_retrieval(monkeypatch)
    monkeypatch.setattr(pipeline, "generate", lambda system, user: calls.append(system) or "Answer. [1]")

    pipeline.answer_question("What are the ATM locations in Sri Lanka for ZX Bank customers?", history=HISTORY)
    assert OPTIMIZER not in calls


def test_follow_up_question_is_rewritten_using_chat_history(monkeypatch):
    seen, calls = {}, []
    _patch_retrieval(monkeypatch, seen)

    def fake_generate(system, user):
        calls.append(system)
        return "house loan interest rate" if system == OPTIMIZER else "The rate is 8.5%. [1]"

    monkeypatch.setattr(pipeline, "generate", fake_generate)

    pipeline.answer_question("What about its interest rate?", history=HISTORY)
    assert OPTIMIZER in calls
    assert seen["query"] == "house loan interest rate"


def test_failed_rewrite_falls_back_to_the_original_question(monkeypatch):
    seen = {}
    _patch_retrieval(monkeypatch, seen)

    def fake_generate(system, user):
        if system == OPTIMIZER:
            raise GenerationError("rate limited")
        return "The rate is 8.5%. [1]"

    monkeypatch.setattr(pipeline, "generate", fake_generate)

    result = pipeline.answer_question("What about its interest rate?", history=HISTORY)
    assert seen["query"] == "What about its interest rate?"
    assert result["abstained"] is False


@pytest.mark.parametrize("blank", ["", "   ", "\n"])
def test_blank_questions_are_rejected(blank):
    with pytest.raises(EmptyQueryError):
        pipeline.answer_question(blank)
