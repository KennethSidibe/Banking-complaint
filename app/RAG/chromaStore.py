# Everything that opens or writes to Chroma. The bi-encoder asks this file for its collection.
from __future__ import annotations

from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings

from database.chromaManager import getChromaClient  # App: one chroma store for the whole app
from RAG.config import RAG_config
from RAG.ragTypes import Chunk


def get_chroma_client(cfg: RAG_config) -> ClientAPI:
    """Open the Chroma database stored on disk."""
    return getChromaClient(cfg.chroma_path)  # App: the app-wide client


def chunk_metadata(chunk: Chunk) -> dict[str, str]:  # App
    """The labels stored next to each embedding in Chroma."""
    return {"source_id": chunk.source_id, "title": chunk.title}


def open_collection(cfg: RAG_config) -> Collection:
    """Python version: the collection where we store the vectors ourselves."""
    client = get_chroma_client(cfg)
    return client.get_or_create_collection(
        name=cfg.collection_py,
        configuration={"hnsw": {"space": "cosine"}},
        embedding_function=None,
    )


def open_lc_store(cfg: RAG_config, embeddings: Embeddings) -> Chroma:
    """LangChain version: the store embeds the texts itself with the embeddings it is given."""
    return Chroma(
        client=get_chroma_client(cfg),
        collection_name=cfg.collection_lc,
        embedding_function=embeddings,
        collection_configuration={"hnsw": {"space": "cosine"}},
    )


def find_missing_chunks(store: Collection | Chroma, chunks: list[Chunk]) -> list[Chunk]:
    """Return the chunks that are not stored yet, so only those get embedded."""
    # both versions have get(ids=..., include=[]), it returns only the ids that exist
    all_ids = [chunk.id for chunk in chunks]
    found = store.get(ids=all_ids, include=[])
    existing_ids = set(found["ids"])
    return [chunk for chunk in chunks if chunk.id not in existing_ids]
