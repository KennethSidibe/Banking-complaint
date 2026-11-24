import json
from datetime import date, timedelta

import pytest

from agent import agentConfig
from agent.investigationAgent import (SUBMIT_TOOL, AgentRun, AgentStopped, InvestigationAgent, buildChatModel,
                                      estimateInputTokens, llmTools)
from agent.toolRegistry import TOOL_REGISTRY
from agent.usageBudget import UsageBudget, openAiCost, worstCaseRunCost
from dependencies import buildLookupTools
from schemas.toolSchemas import PolicyChunk
from tests.fakeData import endTestTransaction, startTestTransaction

# The agent's rules and cost guardrails, without calling a model (no fake model either: the agent gets a real
# ChatOllama object, it is only created, never called). The real runs are in testAgentWithModel.py.
# Tools are the real LookupTools on MySQL with the fake data from tests/fakeData.py (CMP900), rolled back.

CHUNK = PolicyChunk(number=1, chunkId="chunk900", sourceId="KB-002", title="Fee reversals",
                    text="Overdraft fees can be reversed once a year.", score=4.2)

ANSWER = {"recommendationText": "Reverse the fee [chunk900].",
          "factsUsed": ["CMP900: Fee Dispute, OPEN"],
          "citedChunkIds": ["chunk900"],
          "needsHumanApproval": True,
          "confidenceScore": 70}


@pytest.fixture
def dbSession():
    connection, outerTransaction, session = startTestTransaction()
    yield session
    endTestTransaction(connection, outerTransaction, session)


@pytest.fixture
def budget(tmp_path):
    return UsageBudget(tmp_path / "usage.json", dailyLimitUsd=1.0)


def makeAgent(dbSession, budget, provider="openai"):
    # buildChatModel only creates the client object, nothing is sent
    return InvestigationAgent(buildLookupTools(dbSession), buildChatModel("local"), provider, budget)


def makeRun():
    return AgentRun(complaintId="CMP900", provider="openai", model="test-model")


# ===== THE TOOL LIST THE MODEL SEES =====

def testModelSeesEveryLookupToolAndSubmit():
    names = [tool["function"]["name"] for tool in llmTools()]

    assert names == TOOL_REGISTRY.names() + [SUBMIT_TOOL]


def testSubmitToolDoesNotAskForTheComplaintIdOrTheLabel():
    # the code adds those two, the model can't choose them
    submit = llmTools()[-1]["function"]["parameters"]

    assert "complaintId" not in submit["properties"]
    assert "label" not in submit["properties"]


# ===== ONLY THE GIVEN COMPLAINT =====

def testAnotherComplaintIsNotAllowed(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()

    content = agent.runTool(run, "getComplaint", {"complaintId": "CMP901"})

    assert json.loads(content)["code"] == "NOT_ALLOWED"
    assert run.trace[0].error == "NOT_ALLOWED"


def testTheGivenComplaintIsAllowedInAnyCase(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()

    content = agent.runTool(run, "getComplaint", {"complaintId": "cmp900"})

    assert json.loads(content)["complaintId"] == "CMP900"
    assert run.trace[0].tool == "getComplaint"
    assert run.trace[0].error is None


def testAnErrorThatSaysStopEndsTheRun(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()
    # forced failure on the real service, like the other tool tests
    def broken(complaintId):
        raise RuntimeError("boom")
    agent.lookupTools.toolService.getComplaint = broken

    with pytest.raises(AgentStopped, match="TOOL_FAILED"):
        agent.runTool(run, "getComplaint", {"complaintId": "CMP900"})


def testAnErrorThatSaysContinueDoesNotStop(dbSession, budget):
    # CMP900 has no account: NO_ACCOUNT_LINKED says to continue without account facts
    agent = makeAgent(dbSession, budget)
    run = makeRun()

    content = agent.runTool(run, "getFees", {"complaintId": "CMP900"})

    assert json.loads(content)["code"] == "NO_ACCOUNT_LINKED"


def testLongToolOutputIsCut(dbSession, budget, monkeypatch):
    monkeypatch.setattr(agentConfig, "MAX_TOOL_OUTPUT_CHARS", 50)
    agent = makeAgent(dbSession, budget)

    content = agent.runTool(makeRun(), "getComplaint", {"complaintId": "CMP900"})

    assert len(content) < 150
    assert content.endswith("shorter date range]")


# ===== THE DRAFT =====

def testSubmitAcceptsAValidDraft(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()
    run.chunksSeen["chunk900"] = CHUNK

    agent.submit(run, ANSWER)

    assert run.draft.complaintId == "CMP900"
    assert run.draft.label == "System-generated"
    assert run.citedChunks() == [CHUNK]


def testSubmitRefusesAChunkNoSearchReturned(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()

    content = agent.submit(run, ANSWER)

    assert json.loads(content)["code"] == "UNKNOWN_CITATION"
    assert run.draft is None


def testSubmitRefusesAMissingField(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()

    content = agent.submit(run, {"recommendationText": "Reverse the fee."})

    assert json.loads(content)["code"] == "INVALID_INPUT"
    assert run.draft is None


def testSubmitRefusesAConfidenceOver100(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()
    run.chunksSeen["chunk900"] = CHUNK

    content = agent.submit(run, {**ANSWER, "confidenceScore": 150})

    assert json.loads(content)["code"] == "INVALID_INPUT"


def testConfidenceIsCappedWhenTheComplaintHasNoAccount(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()
    run.chunksSeen["chunk900"] = CHUNK
    # CMP900 has no account: getFees returns NO_ACCOUNT_LINKED
    agent.runTool(run, "getFees", {"complaintId": "CMP900"})

    agent.submit(run, ANSWER)

    assert run.draft.confidenceScore == agentConfig.MISSING_FACT_CONFIDENCE_CAP
    assert "capped from 70 to 49 (NO_ACCOUNT_LINKED)" in run.trace[-1].output


def testConfidenceIsKeptWhenNoKeyFactIsMissing(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()
    run.chunksSeen["chunk900"] = CHUNK
    agent.runTool(run, "getComplaint", {"complaintId": "CMP900"})

    agent.submit(run, ANSWER)

    assert run.draft.confidenceScore == 70
    assert run.trace[-1].output == "Draft received."


def testALowerConfidenceIsNotRaisedToTheCap(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()
    run.chunksSeen["chunk900"] = CHUNK
    agent.runTool(run, "getFees", {"complaintId": "CMP900"})

    agent.submit(run, {**ANSWER, "confidenceScore": 30})

    assert run.draft.confidenceScore == 30


# ===== COST GUARDRAILS =====

def testRunStopsBeforeGoingOverItsTokenBudget(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()
    run.inputTokens = agentConfig.RUN_TOKEN_BUDGET - agentConfig.MAX_OUTPUT_TOKENS

    with pytest.raises(AgentStopped, match="RUN_TOKEN_BUDGET"):
        agent.checkBudget(run, estimatedInput=10)


def testRunStopsBeforeGoingOverTodaysOpenAiBudget(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    # the next call could cost up to 10 input + 1,500 output tokens = $0.000751
    budget.add(budget.dailyLimitUsd - 0.0005)

    with pytest.raises(AgentStopped, match="DAILY_OPENAI_BUDGET_USD"):
        agent.checkBudget(makeRun(), estimatedInput=10)


def testLocalRunsDontUseTheOpenAiBudget(dbSession, budget):
    agent = makeAgent(dbSession, budget, provider="local")
    budget.add(budget.dailyLimitUsd)

    # no error: Ollama costs nothing
    agent.checkBudget(makeRun(), estimatedInput=10)


def testEstimateGrowsWithTheConversation():
    from langchain_core.messages import HumanMessage, SystemMessage
    short = estimateInputTokens([SystemMessage("a" * 300)], "")
    longer = estimateInputTokens([SystemMessage("a" * 300), HumanMessage("b" * 3000)], "")

    assert longer > short + 900


def testOpenAiCallCountsItsCostAndCostIsZeroForLocal(dbSession, budget):
    from langchain_core.messages import AIMessage
    response = AIMessage("", usage_metadata={"input_tokens": 10_000, "output_tokens": 1_000, "total_tokens": 11_000})
    openAiRun, localRun = makeRun(), makeRun()

    makeAgent(dbSession, budget).countTokens(openAiRun, response, estimatedInput=0)
    makeAgent(dbSession, budget, provider="local").countTokens(localRun, response, estimatedInput=0)

    # 10,000 x $0.10 / 1M + 1,000 x $0.50 / 1M
    assert openAiRun.costUsd == pytest.approx(0.0015)
    assert localRun.costUsd == 0
    assert budget.usedToday() == pytest.approx(0.0015)


def testCostUsesThePricePerMillionTokens():
    assert openAiCost("gpt-6-luna", 1_000_000, 0) == pytest.approx(0.10)
    assert openAiCost("gpt-6-luna", 0, 1_000_000) == pytest.approx(0.50)


def testWorstCaseRunCost():
    # 60,000 tokens with the most output possible (10 calls x 1,500): 45,000 in + 15,000 out
    assert worstCaseRunCost("gpt-6-luna") == pytest.approx(0.012)


def testAModelWithoutAPriceCantBeCounted():
    with pytest.raises(ValueError, match="No price"):
        openAiCost("gpt-6.2-astra", 1, 1)


def testBudgetAddsUpDuringTheDay(budget):
    budget.add(0.01)
    budget.add(0.005)

    assert budget.usedToday() == pytest.approx(0.015)
    assert budget.remainingToday() == pytest.approx(budget.dailyLimitUsd - 0.015)


def testBudgetStartsAgainOnANewDay(budget):
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    budget.path.write_text(json.dumps({"date": yesterday, "usd": 0.99}))

    assert budget.usedToday() == 0


def testABrokenBudgetFileCountsAsUsedUp(budget):
    budget.path.write_text("not json")

    assert budget.remainingToday() == 0


# ===== TRACE =====

def testTraceKeepsTheChunkIdsASearchReturned(budget):
    # the real BM25 and cross-encoder, like tests/agent/testTools.py (no OpenAI, no LLM)
    from RAG.bm25 import PyBM25Retriever
    from RAG.config import CONFIG
    from RAG.crossEncoder import PyCrossEncoderReranker
    from RAG.policyChunker import PyDocxChunker, load_or_build_chunks
    chunks = load_or_build_chunks(PyDocxChunker(CONFIG))
    funnel = (PyBM25Retriever(chunks, CONFIG), [PyCrossEncoderReranker(CONFIG)])
    agent = InvestigationAgent(buildLookupTools(None, policyFunnel=funnel), buildChatModel("local"), "local", budget)
    run = makeRun()

    agent.runTool(run, "searchPolicies", {"question": "overdraft fee reversal", "maxResults": 3})

    step = run.trace[0]
    assert len(step.chunkIds) == 3
    # every id in the trace can be cited, and nothing else was seen
    assert step.chunkIds == list(run.chunksSeen)


def testTraceHasNoChunkIdsForOtherTools(dbSession, budget):
    agent = makeAgent(dbSession, budget)
    run = makeRun()

    agent.runTool(run, "getComplaint", {"complaintId": "CMP900"})

    assert run.trace[0].chunkIds is None
