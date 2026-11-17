# Everything that opens or writes to Chroma. The bi-encoder asks this file for its collection.
from __future__ import annotations

from chromadb.api import ClientAPI

from database.chromaManager import getChromaClient  # App: one chroma store for the whole app
from RAG.config import RAG_config
from RAG.ragTypes import Chunk


def get_chroma_client(cfg: RAG_config) -> ClientAPI:
    """Open the Chroma database stored on disk."""
    return getChromaClient(cfg.chroma_path)  # App: the app-wide client


def chunk_metadata(chunk: Chunk) -> dict[str, str]:  # App
    """The labels stored next to each embedding in Chroma."""
    return {"source_id": chunk.source_id, "title": chunk.title}
