import os
from functools import lru_cache

import chromadb

COLLECTION_NAME = "zx_bank"


@lru_cache(maxsize=1)
def get_client():
    return chromadb.PersistentClient(path=os.getenv("CHROMA_PATH", "./vectorstore/chroma"))


def get_collection(name: str = COLLECTION_NAME):
    return get_client().get_or_create_collection(name=name)


def reset_collection(name: str = COLLECTION_NAME):
    """Drop and recreate the collection so a re-index never keeps stale chunks."""
    client = get_client()
    # list_collections() returns names in newer chromadb and Collection objects in older ones
    existing = {getattr(c, "name", c) for c in client.list_collections()}
    if name in existing:
        client.delete_collection(name)
    return client.get_or_create_collection(name=name)


def add_chunks(chunks, embeddings) -> None:
    # upsert, not add: add() silently keeps the OLD text when a chunk id already exists
    get_collection().upsert(
        ids=[c.chunk_id for c in chunks],
        embeddings=embeddings,
        documents=[c.text for c in chunks],
        metadatas=[
            {
                "document_id": c.document_id,
                "source": c.source,
                "section": c.section,
                "heading_path": c.heading_path,
            }
            for c in chunks
        ],
    )
