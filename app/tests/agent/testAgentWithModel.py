import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from agent import agentConfig
from agent.usageBudget import UsageBudget
from database.databaseManager import agentEngine
from dependencies import buildLookupTools, buildRecommendationService
from models.models import Recommendation
from services.agentService import AgentService
from tests.fakeData import endTestTransaction, startTestTransaction

# Real runs of the investigation agent, with the real model: OpenAI costs money, Ollama is heavy on 8 GB.
# Run on purpose only:  pytest -m agent tests/agent/testAgentWithModel.py -k local   (or -k openai)
# The tools read the course data through the agent's account, the draft is saved in a transaction that is
# rolled back. OpenAI runs count in the real daily budget (agent/openaiUsage.json).
# Every run's trace is written to tests/agent/results/agent_traces.json (5.2.2 evidence).

pytestmark = pytest.mark.agent

TRACES_FILE = Path(__file__).parent / "results" / "agent_traces.json"

# a fee dispute with an account, and a complaint with no account
COMPLAINTS = ["CMP001", "CMP031"]


@pytest.fixture
def dbSession():
    connection, outerTransaction, session = startTestTransaction()
    yield session
    endTestTransaction(connection, outerTransaction, session)


def saveTrace(job):
    TRACES_FILE.parent.mkdir(exist_ok=True)
    traces = json.loads(TRACES_FILE.read_text()) if TRACES_FILE.exists() else []
    traces.append({
        "ranAt": datetime.now().isoformat(timespec="seconds"),
        "complaintId": job.complaintId,
        "provider": job.provider,
        "model": job.run.model,
        "status": job.status,
        "error": job.error,
        "modelCalls": job.run.modelCalls,
        "inputTokens": job.run.inputTokens,
        "outputTokens": job.run.outputTokens,
        "costUsd": job.run.costUsd,
        "trace": [asdict(step) for step in job.run.trace],
        "draft": job.run.draft.model_dump() if job.run.draft else None,
    })
    TRACES_FILE.write_text(json.dumps(traces, indent=2, default=str))


@pytest.mark.parametrize("provider", ["local", "openai"])
@pytest.mark.parametrize("complaintId", COMPLAINTS)
def testAgentDraftsAndSavesARecommendation(dbSession, provider, complaintId):
    agentService = AgentService(openToolSession=lambda: Session(agentEngine),
                                openAppSession=lambda: dbSession,
                                buildTools=buildLookupTools,
                                buildRecommendationService=buildRecommendationService,
                                budget=UsageBudget(agentConfig.OPENAI_USAGE_FILE,
                                                   agentConfig.DAILY_OPENAI_BUDGET_USD))
    job = agentService.startInvestigation(complaintId, "EMP001", provider)
    # wait for the worker thread
    agentService.executor.shutdown(wait=True)
    saveTrace(job)

    assert job.status == "done", job.error
    assert job.run.trace[0].tool == "getComplaint"
    assert job.run.trace[-1].tool == "submitRecommendation"
    assert job.run.totalTokens() <= agentConfig.RUN_TOKEN_BUDGET
    # every tool input stayed on this complaint
    for step in job.run.trace:
        assert step.input.get("complaintId", complaintId).upper() == complaintId

    saved = dbSession.get(Recommendation, job.result.recommendationId)
    assert saved.recommendationText.startswith("[System-generated DRAFT")
    assert 0 <= saved.confidenceScore <= 100


@pytest.mark.parametrize("provider", ["local", "openai"])
def testRejectedDraftIsFixedThenApproved(dbSession, provider):
    # the human approval loop with the real model: draft -> rejected with feedback -> new draft -> approved
    agentService = AgentService(openToolSession=lambda: Session(agentEngine),
                                openAppSession=lambda: dbSession,
                                buildTools=buildLookupTools,
                                buildRecommendationService=buildRecommendationService,
                                budget=UsageBudget(agentConfig.OPENAI_USAGE_FILE,
                                                   agentConfig.DAILY_OPENAI_BUDGET_USD))
    job = agentService.startInvestigationAndWait("CMP001", "EMP001", provider, requireApproval=True)
    assert job.status == "awaitingApproval", job.error
    firstDraft = job.run.draft.recommendationText

    agentService.reviewJob(job.jobId, approved=False,
                           feedback="Say which fee and which transaction you looked at, with their ids.")
    agentService.executor.shutdown(wait=True)
    saveTrace(job)
    assert job.status == "awaitingApproval", job.error
    assert job.run.draft.recommendationText != firstDraft

    agentService.reviewJob(job.jobId, approved=True)
    assert job.status == "done"
    assert len(job.run.reviews) == 2
