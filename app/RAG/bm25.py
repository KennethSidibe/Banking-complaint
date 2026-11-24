# Stage 1: keyword search over every chunk with BM25.
from __future__ import annotations

import re
import warnings

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi

from RAG.config import RAG_config
from RAG.ragTypes import Candidate, Chunk, Retriever, top_k

# langchain-community is being sunset and has no replacement yet. Hide only that notice.
# This must stay above the langchain_community import, which triggers the warning.
warnings.filterwarnings(
    "ignore",
    message="`langchain-community` is being sunset",
    category=DeprecationWarning,
)

from langchain_community.retrievers import BM25Retriever


def tokenize(text:str) -> list[str]:
    lowered_text = text.lower()
    return re.findall(r"[a-z0-9]+", lowered_text)

def chunk_to_document(chunk: Chunk) -> Document:
    """Convert a Chunk to a LangChain Document, keeping its id."""
    return Document(id=chunk.id, page_content=chunk.text)


class PyBM25Retriever(Retriever):

    # Python BM25 retriever flow
    # load page
    # split text
        # recursive sentence
        # tokenize with sentence transformer
    # chunk tokens

    # INIT
        # tokenize each chunk's text (whole chunk) into unique words
        # retriever count words, chars and IDF based on all chunks' token


    # tokenize query
    # rank chunks with query


    name = "bm25"

    def __init__(self, chunks: list[Chunk], cfg:RAG_config) -> None:
        self.chunks = chunks
        self.cfg = cfg
        tokenized_corpus = [tokenize(chunk.text) for chunk in chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def retrieve(self, query:str) -> list[Candidate]:
        query_tokens = tokenize(query)
        scores = self.bm25.get_scores(query_tokens)

        candidates = []
        for chunk, score in zip(self.chunks, scores):
            bm25_score = float(score)
            candidates.append(Candidate(chunk=chunk,
                                        score = bm25_score,
                                        trail={self.name:bm25_score}))

        return top_k(candidates, self.cfg.bm25_k)

class LCBM25Retriever(Retriever):
    """LangChain version: BM25Retriever does the scoring but hides the scores."""

    name = "bm25_lc"

    def __init__(self, chunks: list[Chunk], cfg: RAG_config) -> None:
        self.chunks_by_id = {chunk.id: chunk for chunk in chunks}
        documents = [chunk_to_document(chunk) for chunk in chunks]
        self.retriever = BM25Retriever.from_documents(
            documents,
            k=cfg.bm25_k,
            preprocess_func=tokenize,
        )

    def retrieve(self, query: str) -> list[Candidate]:
        documents = self.retriever.invoke(query)

        candidates = []
        for rank, document in enumerate(documents):
            assert document.id is not None
            chunk = self.chunks_by_id[document.id]
            # BM25Retriever returns no scores, so this is based on rank only.
            rank_score = 1 / (rank + 1)
            candidates.append(Candidate(chunk=chunk,
                                        score=rank_score,
                                        trail={self.name:rank_score}))

        return candidates
