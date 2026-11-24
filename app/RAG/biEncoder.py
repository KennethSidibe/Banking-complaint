# Stage 2: keep the candidates whose embedding is closest to the question's.
from __future__ import annotations

from langchain_core.embeddings import Embeddings  # App: type shared by OpenAI and Ollama embeddings
from langchain_ollama import OllamaEmbeddings
from langchain_openai import OpenAIEmbeddings  # App: OpenAI provider

from RAG.chromaStore import chunk_metadata, find_missing_chunks, open_collection, open_lc_store
from RAG.config import RAG_config
from RAG.providers import document_prefix, embed_documents, embed_query, query_prefix
from RAG.ragTypes import Candidate, Chunk, Reranker


class PyBiEncoderReranker(Reranker):
    """Python version: embed with Ollama and search with Chroma directly."""

    # BiEncoder Workflow

    # get chunk from BM25 retriever
    # embed chunks using embed model, only un-embedded chunks
    # store newly embedded chunks in chroma db
    # embed query
    # query chroma db most relevant score based on embedded query
    # output k relevant embeddings
    # retrieve relevant scores based on embeddings ids

    name = "bi_encoder"

    def __init__(self, cfg: RAG_config) -> None:
        self.cfg = cfg
        self.collection = open_collection(cfg)

    def index(self, chunks: list[Chunk]) -> None:
        """Embed and store only the chunks Chroma doesn't have yet."""
        missing = find_missing_chunks(self.collection, chunks)

        print(f"{self.name}: {len(chunks) - len(missing)} already stored, embedding {len(missing)}")
        batch_size = self.cfg.embed_batch_size

        for start in range(0, len(missing), batch_size):
            batch = missing[start:start+batch_size]
            vectors = embed_documents(self.cfg, [chunk.text for chunk in batch])  # App: OpenAI or Ollama
            self.collection.upsert(
                ids= [chunk.id for chunk in batch],
                embeddings=[list(vector) for vector in vectors],  # App
                documents = [chunk.text for chunk in batch],
                metadatas=[chunk_metadata(chunk) for chunk in batch],  # App
            )

    def rerank(self, query: str, candidates: list[Candidate]) -> list[Candidate]:
        candidates_by_id = {
            candidate.chunk.id:candidate for candidate in candidates
        }
        query_embedding = embed_query(self.cfg, query)  # App: OpenAI or Ollama

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=self.cfg.bi_encoder_k,
            ids=list(candidates_by_id),
            include=["distances"])
        distances = results["distances"]
        assert distances is not None

        reranked = []
        for chunk_id, distance in zip(results["ids"][0], distances[0]):
            similarity = 1 - distance
            candidate = candidates_by_id[chunk_id]
            reranked.append(candidate.rescored(self.name, similarity))


        return reranked

class LCBiEncoderReranker(Reranker):
    """LangChain version: the store embeds and searches for you."""

    name = "bi_encoder_lc"

    def __init__(self, cfg: RAG_config) -> None:
        self.cfg = cfg
        # App: OpenAI or Ollama, both are LangChain Embeddings so Chroma takes either
        embeddings: Embeddings
        if cfg.provider == "openai":
            embeddings = OpenAIEmbeddings(model=cfg.EMBED_MODEL)
        else:
            embeddings = OllamaEmbeddings(model=cfg.EMBED_MODEL)
        self.store = open_lc_store(cfg, embeddings)

    def index(self, chunks: list[Chunk]) -> None:
        """Embed and store only the chunks Chroma doesn't have yet."""
        missing = find_missing_chunks(self.store, chunks)
        print(f"{self.name}: {len(chunks) - len(missing)} already stored, embedding {len(missing)}")

        batch_size = self.cfg.embed_batch_size
        for start in range(0, len(missing), batch_size):
            batch = missing[start : start + batch_size]
            texts = [document_prefix(self.cfg) + chunk.text for chunk in batch]  # App: prefix only for nomic
            self.store.add_texts(
                texts,
                metadatas=[chunk_metadata(chunk) for chunk in batch],  # App
                ids=[chunk.id for chunk in batch],
            )

    def rerank(self, query: str, candidates: list[Candidate]) -> list[Candidate]:
        candidates_by_id = {candidate.chunk.id: candidate for candidate in candidates}

        results = self.store.similarity_search_with_score(
            query_prefix(self.cfg) + query,  # App: prefix only for nomic
            k=self.cfg.bi_encoder_k,
            ids=list(candidates_by_id),
        )

        reranked = []
        for document, distance in results:
            assert document.id is not None  # we set every id in index
            similarity = 1 - distance
            candidate = candidates_by_id[document.id]
            reranked.append(candidate.rescored(self.name, similarity))
        return reranked
