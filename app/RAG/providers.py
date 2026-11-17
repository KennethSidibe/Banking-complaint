# App: ===== OPENAI CLIENT AND EMBEDDINGS FOR BOTH PROVIDERS =====
# Turn texts into vectors with OpenAI or Ollama, depending on cfg.provider.
from __future__ import annotations

import ollama
from openai import OpenAI  # App: OpenAI provider

from RAG.config import RAG_config


openai_client: OpenAI | None = None

def get_openai_client() -> OpenAI:
    """Create the OpenAI client once. It reads OPENAI_API_KEY from the environment."""
    global openai_client
    if openai_client is None:
        openai_client = OpenAI()
    return openai_client

# nomic-embed-text was trained with these prefixes, OpenAI's models don't use them
def document_prefix(cfg: RAG_config) -> str:
    return "" if cfg.provider == "openai" else "search_document: "

def query_prefix(cfg: RAG_config) -> str:
    return "" if cfg.provider == "openai" else "search_query: "

def embed_documents(cfg: RAG_config, texts: list[str]) -> list[list[float]]:
    """Return one vector per text, from OpenAI or Ollama depending on the provider."""
    texts = [document_prefix(cfg) + text for text in texts]
    if cfg.provider == "openai":
        response = get_openai_client().embeddings.create(model=cfg.EMBED_MODEL, input=texts)
        return [item.embedding for item in response.data]
    response = ollama.embed(model=cfg.EMBED_MODEL, input=texts)
    return [list(vector) for vector in response.embeddings]

def embed_query(cfg: RAG_config, query: str) -> list[float]:
    """Return the question's vector, from OpenAI or Ollama depending on the provider."""
    text = query_prefix(cfg) + query
    if cfg.provider == "openai":
        response = get_openai_client().embeddings.create(model=cfg.EMBED_MODEL, input=[text])
        return response.data[0].embedding
    response = ollama.embed(model=cfg.EMBED_MODEL, input=text)
    return list(response.embeddings[0])
