class RAGError(Exception):
    """Base exception for the RAG application."""


class EmptyQueryError(RAGError):
    """The question was empty or whitespace."""


class GenerationError(RAGError):
    pass
