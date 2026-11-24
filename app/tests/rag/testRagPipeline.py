import pytest

from RAG.config import CONFIG
from RAG.contextBuilder import ContextBuilder
from RAG.generators import LCGenerator, PyGenerator
from RAG.pipeline import answer_question

# these load the real models and call the real ollama, so they only run with: pytest -m rag
# they check that every stage gives something back, not that the answer is right
pytestmark = pytest.mark.rag


def testChunksAreBuiltFromApprovedPolicies(chunks):
    assert len(chunks) > 0
    for chunk in chunks:
        assert len(chunk.text) >= CONFIG.min_chunk_chars
        assert chunk.source_id
        assert chunk.source_id != "KB-001-OLD"


def testChunksAreStoredInChromaWithTheirSource(funnel, chunks):
    _, rerankers = funnel
    biEncoder = rerankers[0]

    stored = biEncoder.collection.get(ids=[chunks[0].id], include=["metadatas"])
    assert stored["ids"] == [chunks[0].id]
    assert stored["metadatas"][0]["source_id"] == chunks[0].source_id


def testBm25ReturnsCandidates(stageResults):
    candidates = stageResults["bm25"]
    assert 0 < len(candidates) <= CONFIG.bm25_k


def testFunnelUsesTheSelectedProvider(funnel):
    _, rerankers = funnel
    names = [reranker.name for reranker in rerankers]
    assert ("late_interaction" in names) == CONFIG.use_late_interaction


def testBiEncoderReturnsCandidates(stageResults):
    candidates = stageResults["bi_encoder"]
    assert 0 < len(candidates) <= CONFIG.bi_encoder_k

    bm25Ids = {candidate.chunk.id for candidate in stageResults["bm25"]}
    assert {candidate.chunk.id for candidate in candidates} <= bm25Ids


def testLateInteractionReturnsCandidates(stageResults):
    if not CONFIG.use_late_interaction:
        pytest.skip("late interaction is off for this provider")
    candidates = stageResults["late_interaction"]
    assert 0 < len(candidates) <= CONFIG.late_k

    biEncoderIds = {candidate.chunk.id for candidate in stageResults["bi_encoder"]}
    assert {candidate.chunk.id for candidate in candidates} <= biEncoderIds


def testCrossEncoderReturnsCandidates(stageResults):
    candidates = stageResults["cross_encoder"]
    assert 0 < len(candidates) <= CONFIG.cross_encoder_k

    # every stage that ran has written its score in the trail
    assert set(candidates[0].trail) == set(stageResults)


def testContextHasNumberedSources(stageResults):
    contextBuilder = ContextBuilder(CONFIG)
    selected = contextBuilder.select(stageResults["cross_encoder"])
    context = contextBuilder.build(selected)

    assert 0 < len(selected) <= CONFIG.context_k
    assert context.startswith("[1] ")
    assert selected[0].chunk.source_id in context


def testPythonGeneratorGivesAnAnswer(funnel, question):
    retriever, rerankers = funnel
    answer, sources = answer_question(question, retriever, rerankers, ContextBuilder(CONFIG), PyGenerator(CONFIG))

    assert answer.strip()
    assert len(sources) > 0


def testLangChainGeneratorGivesAnAnswer(funnel, question):
    retriever, rerankers = funnel
    answer, sources = answer_question(question, retriever, rerankers, ContextBuilder(CONFIG), LCGenerator(CONFIG))

    assert answer.strip()
    assert len(sources) > 0
