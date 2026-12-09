from dataclasses import replace

import pytest
import tiktoken
from langchain_text_splitters import TokenTextSplitter

from agent.usageBudget import UsageBudget
from dependencies import buildLookupTools, buildRecommendationService
from errors import InvalidInputError
from RAG.config import CONFIG
from RAG.policyChunker import PyDocxChunker, build_splitters, load_or_build_chunks
from services.agentService import AgentService

# The API-only switch (USE_LOCAL_MODELS=false in secrets/.env.dev, for the EC2 t3.micro), without calling a model.
# The funnel itself (no cross-encoder) is not built here: it would embed the new chunks with OpenAI.


def apiOnly(**changes):
    # the config the server gets with USE_LOCAL_MODELS=false
    return replace(CONFIG, use_local_models=False, **changes)


# ===== THE POLICY SPLITTER =====

def testApiOnlySplitsWithTiktoken():
    characterSplitter, tokenSplitter = build_splitters(apiOnly())

    assert isinstance(tokenSplitter, TokenTextSplitter)


def testApiOnlyChunksAreShortAndHaveTheirOwnCache(tmp_path):
    chunks = load_or_build_chunks(PyDocxChunker(apiOnly(chunks_dir=str(tmp_path))))

    assert len(chunks) > 0
    # its own file, so the chunks of the local tokenizer (chunks_docx.json) are never mixed with these
    assert (tmp_path / "chunks_docx_tiktoken.json").exists()
    assert not (tmp_path / "chunks_docx.json").exists()
    encoding = tiktoken.get_encoding("cl100k_base")
    for chunk in chunks:
        assert len(encoding.encode(chunk.text)) <= CONFIG.tokens_per_chunk


# ===== THE AGENT =====

@pytest.fixture
def agentService(tmp_path):
    # createJob refuses or queues without opening a session or calling a model, so no session is needed
    return AgentService(openToolSession=lambda: None, openAppSession=lambda: None,
                        buildTools=buildLookupTools, buildRecommendationService=buildRecommendationService,
                        budget=UsageBudget(tmp_path / "usage.json", dailyLimitUsd=1.0))


def testApiOnlyRefusesTheLocalProvider(agentService, monkeypatch):
    monkeypatch.setattr("RAG.config.USE_LOCAL_MODELS", False)

    with pytest.raises(InvalidInputError):
        agentService.createJob("CMP001", "EMP001", "local", "test")
    assert agentService.jobs == {}


def testApiOnlyStillTakesOpenai(agentService, monkeypatch):
    monkeypatch.setattr("RAG.config.USE_LOCAL_MODELS", False)

    job = agentService.createJob("CMP001", "EMP001", "openai", "test")

    assert job.status == "queued"
    assert job.provider == "openai"


def testLocalProviderStillWorksOnTheMac(agentService, monkeypatch):
    monkeypatch.setattr("RAG.config.USE_LOCAL_MODELS", True)

    job = agentService.createJob("CMP001", "EMP001", "local", "test")

    assert job.provider == "local"
