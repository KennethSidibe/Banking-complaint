import pytest

from RAG.bm25 import PyBM25Retriever
from RAG.config import CONFIG
from RAG.contextBuilder import ContextBuilder
from RAG.crossEncoder import PyCrossEncoderReranker
from RAG.policyChunker import PyDocxChunker

# The RAG pipeline without an OpenAI key: ingestion, chunking, BM25, cross-encoder and the context.
# The embedding stage (bi-encoder) and the answer need OpenAI, they are tested in testRagPipeline.py (pytest -m rag).
# Runs in the normal pytest run and in GitHub Actions. The first run downloads 2 small models
# from Hugging Face: all-mpnet-base-v2 (token splitter) and the cross-encoder.

QUESTION = "Who must approve a compensation payment of CAD 1,000.01?"


# built from the .docx files, not read from the chunk cache, so the chunking really runs
@pytest.fixture(scope="module")
def freshChunks():
    return PyDocxChunker(CONFIG).load()


@pytest.fixture(scope="module")
def bm25Candidates(freshChunks):
    return PyBM25Retriever(freshChunks, CONFIG).retrieve(QUESTION)


@pytest.fixture(scope="module")
def crossEncoderCandidates(bm25Candidates):
    # the bi-encoder would normally keep 30 between these two stages, here BM25's best 30 stand in for it
    return PyCrossEncoderReranker(CONFIG).rerank(QUESTION, bm25Candidates[:CONFIG.bi_encoder_k])


def testEveryApprovedPolicyIsChunked(freshChunks):
    approvedIds = {row["source_id"] for row in PyDocxChunker(CONFIG).read_manifest()}
    chunkedIds = {chunk.source_id for chunk in freshChunks}

    assert chunkedIds == approvedIds
    assert "KB-001-OLD" not in chunkedIds


def testChunksHaveTextAndUniqueIds(freshChunks):
    ids = [chunk.id for chunk in freshChunks]
    assert len(ids) == len(set(ids))
    for chunk in freshChunks:
        assert len(chunk.text) >= CONFIG.min_chunk_chars
        assert chunk.title


def testBm25ScoresChunksBestFirst(freshChunks, bm25Candidates):
    assert len(bm25Candidates) == min(CONFIG.bm25_k, len(freshChunks))
    scores = [candidate.score for candidate in bm25Candidates]
    assert scores == sorted(scores, reverse=True)
    assert scores[0] > 0
    assert list(bm25Candidates[0].trail) == ["bm25"]


def testCrossEncoderKeepsTheBestCandidates(bm25Candidates, crossEncoderCandidates):
    assert len(crossEncoderCandidates) == CONFIG.cross_encoder_k
    scores = [candidate.score for candidate in crossEncoderCandidates]
    assert scores == sorted(scores, reverse=True)

    # every candidate comes from BM25 and has both scores in its trail
    bm25Ids = {candidate.chunk.id for candidate in bm25Candidates}
    for candidate in crossEncoderCandidates:
        assert candidate.chunk.id in bm25Ids
        assert set(candidate.trail) == {"bm25", "cross_encoder"}


def testContextIsReadyForTheLlm(crossEncoderCandidates):
    contextBuilder = ContextBuilder(CONFIG)
    selected = contextBuilder.select(crossEncoderCandidates)
    context = contextBuilder.build(selected)

    assert len(selected) == CONFIG.context_k
    assert context.startswith("[1] ")
    assert f"[{CONFIG.context_k}] " in context
    for candidate in selected:
        assert candidate.chunk.source_id in context
