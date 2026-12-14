import re
import time
import uuid

from app.core.exceptions import EmptyQueryError, GenerationError
from app.core.logging import get_logger
from app.generation.abstention import ABSTENTION_MESSAGE, is_evidence_sufficient
from app.generation.citations import validate_citations
from app.generation.llm import generate
from app.generation.prompts import build_user_prompt, load_system_prompt
from app.rag.smalltalk import detect_smalltalk, strip_leading_greeting
from app.retrieval.hybrid_retriever import hybrid_retrieve
from app.retrieval.reranker import rerank

logger = get_logger(__name__)

DEFAULT_CANDIDATE_K = 90  # also used by the evaluation runner so it measures the real pipeline

_FOLLOW_UP_WORDS = {"it", "its", "that", "this", "those", "these", "they", "them", "there", "also", "else", "same", "more", "again"}


def _looks_like_follow_up(question: str) -> bool:
    """Only follow-ups ('what about its interest rate?') need the chat history to be searchable."""
    words = re.findall(r"[a-z']+", question.lower())
    if len(words) <= 5:
        return True
    if words[0] in {"and", "but", "so", "then"} or " ".join(words[:2]) in {"what about", "how about"}:
        return True
    return bool(_FOLLOW_UP_WORDS & set(words))


def _reformulate_query(question: str, history: list[dict]) -> str:
    """Combines history + question into a standalone search query when the question is a follow-up."""
    if not history or not _looks_like_follow_up(question):
        return question

    past_user_msgs = [m.get("content", "") for m in history if m.get("role") == "user"]
    if not past_user_msgs:
        return question

    recent_context = past_user_msgs[-1]
    prompt = (
        f"Given the conversation topic: '{recent_context}', rewrite the follow-up "
        f"question '{question}' into a single specific search query. "
        "If the question is already complete and self-contained, output it unchanged. "
        "Output ONLY the search query:"
    )
    try:
        return generate("You are a search query optimizer.", prompt).strip() or question
    except GenerationError as exc:
        # e.g. a Groq rate limit: searching with the original question beats failing the whole request
        logger.warning(f"Query reformulation failed, using the original question: {exc}")
        return question


def answer_question(
    question: str,
    history: list[dict] | None = None,
    candidate_k: int = DEFAULT_CANDIDATE_K,
    top_k: int = 5,
) -> dict:
    if not question or not question.strip():
        raise EmptyQueryError("Please enter a question.")

    request_id = str(uuid.uuid4())[:8]
    history = history or []
    logger.info(f"[{request_id}] query='{question}' history_len={len(history)}")

    # Greetings / thanks / "who are you" are answered directly: retrieval would only score
    # them far below the abstention threshold and refuse.
    smalltalk_reply = detect_smalltalk(question)
    if smalltalk_reply:
        logger.info(f"[{request_id}] smalltalk=True")
        return {
            "answer": smalltalk_reply,
            "sources": [],
            "abstained": False,
            "citation_warnings": [],
            "smalltalk": True,
        }

    # "Hi, what documents does a house loan need?" -> search for the real question only
    question = strip_leading_greeting(question)

    # 1. Reformulate search query using history context for follow-up questions
    search_query = _reformulate_query(question, history)
    if search_query != question:
        logger.info(f"[{request_id}] reformulated_query='{search_query}'")

    # 2. Hybrid retrieve & rerank with performance timing
    t0 = time.perf_counter()
    candidates = hybrid_retrieve(search_query, top_k=candidate_k)
    chunks = rerank(search_query, candidates, top_k=top_k)
    retrieval_ms = (time.perf_counter() - t0) * 1000
    best = max((c.get("rerank_score", float("-inf")) for c in chunks), default=None)
    logger.info(f"[{request_id}] chunks={len(chunks)} best_rerank_score={best} retrieval_ms={retrieval_ms:.0f}")

    # 3. Evidence check / Abstention gate
    if not is_evidence_sufficient(chunks):
        logger.info(f"[{request_id}] abstained=True")
        return {
            "answer": ABSTENTION_MESSAGE,
            "sources": [],
            "abstained": True,
            "citation_warnings": [],
        }

    # 4. Generate grounded response with timing
    t1 = time.perf_counter()
    user_prompt = build_user_prompt(question, chunks, history=history)
    answer_text = generate(load_system_prompt(), user_prompt)
    llm_ms = (time.perf_counter() - t1) * 1000
    logger.info(f"[{request_id}] llm_ms={llm_ms:.0f}")

    # 5. Extract sources & Validate citations
    sources = [
        {
            "source": c.get("metadata", {}).get("source", "Unknown Document"),
            "section": c.get("metadata", {}).get("section", "General"),
        }
        for c in chunks
    ]

    warnings = validate_citations(answer_text, len(chunks))
    if warnings:
        logger.warning(f"[{request_id}] citation_warnings={warnings}")

    return {
        "answer": answer_text,
        "sources": sources,
        "abstained": False,
        "citation_warnings": warnings,
    }
