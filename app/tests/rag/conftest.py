import ollama
import pytest

from RAG.app_modular_rag import (
    CONFIG,
    TEST_QUERIES,
    PyDocxChunker,
    build_funnel,
    load_or_build_chunks,
)


@pytest.fixture(scope="session")
def ollamaReady():
    # skip instead of fail when ollama is closed or a model is missing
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
def funnel(ollamaReady):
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
