import os

import ollama
import pytest

from RAG.config import CONFIG, TEST_QUERIES
from RAG.pipeline import build_funnel
from RAG.policyChunker import PyDocxChunker, load_or_build_chunks


# the tests use whichever provider PROVIDER selects in RAG/config.py
# skip instead of fail when that provider can't be reached
@pytest.fixture(scope="session")
def providerReady():
    if CONFIG.provider == "openai":
        if not os.getenv("OPENAI_API_KEY"):
            pytest.skip("OPENAI_API_KEY is not set in secrets/.env.dev")
        return

    try:
        installed = [model.model or "" for model in ollama.list().models]
    except Exception:
        pytest.skip("Ollama is not running")
    for needed in [CONFIG.EMBED_MODEL, CONFIG.llm_model]:
        if not any(name.startswith(needed) for name in installed):
            pytest.skip(f"Ollama model {needed} is not installed")


@pytest.fixture(scope="session")
def chunks():
    return load_or_build_chunks(PyDocxChunker(CONFIG))


# building the funnel loads every model and embeds new chunks, so it runs once for all the tests
@pytest.fixture(scope="session")
def funnel(providerReady):
    return build_funnel(CONFIG)


@pytest.fixture(scope="session")
def question():
    return TEST_QUERIES[0]


# runs the question through each stage once and keeps what every stage returned
@pytest.fixture(scope="session")
def stageResults(funnel, question):
    retriever, rerankers = funnel
    results = {}
    candidates = retriever.retrieve(question)
    results[retriever.name] = candidates
    for reranker in rerankers:
        candidates = reranker.rerank(question, candidates)
        results[reranker.name] = candidates
    return results
