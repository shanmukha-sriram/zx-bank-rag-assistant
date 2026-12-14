from pathlib import Path

from app.core.logging import get_logger
from app.embeddings.embedder import embed_texts
from app.ingestion.chunker import chunk_document
from app.ingestion.cleaner import clean_text
from app.ingestion.loader import load_markdown_documents
from app.ingestion.parser import parse_sections
from app.vectorstore.chroma import add_chunks, get_collection, reset_collection

logger = get_logger(__name__)

DEFAULT_DATA_DIR = Path("data/raw/zx_bank")


def build_index(data_dir: Path = DEFAULT_DATA_DIR) -> int:
    """Load -> clean -> parse -> chunk -> embed -> store. Rebuilds the index from scratch."""
    chunks = []
    seen: dict[str, str] = {}  # normalised text -> first file that had it

    for doc in load_markdown_documents(data_dir):
        cleaned = clean_text(doc.raw_text)
        fingerprint = " ".join(cleaned.split())
        if fingerprint in seen:
            # identical documents under two file names would fill the top-k with copies
            logger.warning(f"Skipping '{doc.source}': identical to '{seen[fingerprint]}'")
            continue
        seen[fingerprint] = doc.source
        chunks.extend(chunk_document(doc.document_id, doc.source, parse_sections(cleaned)))

    if not chunks:
        raise FileNotFoundError(f"No markdown documents found in {data_dir}")

    reset_collection()
    add_chunks(chunks, embed_texts([c.text for c in chunks]))
    return get_collection().count()


def ensure_index(data_dir: Path = DEFAULT_DATA_DIR) -> int:
    """Build the index only if it is empty (e.g. the first start on a fresh cloud container)."""
    count = get_collection().count()
    return count if count else build_index(data_dir)
