from pathlib import Path

import chromadb
from chromadb.api import ClientAPI

# one chroma store for the whole app, not only the RAG
# the folder is created on the first run and is gitignored
CHROMA_PATH = str(Path(__file__).parent / "chromaStore")


def getChromaClient(path: str = CHROMA_PATH) -> ClientAPI:
    return chromadb.PersistentClient(path=path)
