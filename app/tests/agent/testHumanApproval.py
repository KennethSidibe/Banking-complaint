import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage

from agent import agentConfig
from agent.investigationAgent import AgentRun, InvestigationAgent, buildChatModel
from agent.usageBudget import UsageBudget
from app import app
from dependencies import buildLookupTools, buildRecommendationService, getAgentService
from errors import AgentJobNotAwaitingApprovalError, InvalidInputError
from models.models import AuditLog, Recommendation
from schemas.toolSchemas import RecommendationDraft
from services.agentService import AgentJob, AgentService
from tests.fakeData import endTestTransaction, startTestTransaction

# The human approval loop (requireApproval), without calling a model: each test starts from a job that already
# has its draft and waits for the analyst. Real services on MySQL with tests/fakeData.py (CMP900, EMP900), rolled back.
# The real loop with a model (reject, the agent fixes the draft, approve) is not tested here.


@pytest.fixture
def dbSession():
    connection, outerTransaction, session = startTestTransaction()
    yield session
    endTestTransaction(connection, outerTransaction, session)


@pytest.fixture
def agentService(dbSession, tmp_path):
    return AgentService(openToolSession=lambda: dbSession, openAppSession=lambda: dbSession,
                        buildTools=buildLookupTools, buildRecommendationService=buildRecommendationService,
                        budget=UsageBudget(tmp_path / "usage.json", dailyLimitUsd=1.0))


def addWaitingJob(agentService, jobId="job900"):
    # what runAgent leaves behind when requireApproval is on: a draft, status awaitingApproval, nothing saved
    job = AgentJob(jobId=jobId, complaintId="CMP900", analystId="EMP900", provider="local",
                   status="awaitingApproval", requireApproval=True)
    job.run = AgentRun(complaintId="CMP900", provider="local", model="test-model")
    job.run.draft = RecommendationDraft(complaintId="CMP900", recommendationText="Reverse the fee.",
                                        factsUsed=["CMP900: Fee Dispute, OPEN"], citedChunkIds=[],
                                        needsHumanApproval=True, confidenceScore=70)
    agentService.jobs[jobId] = job
    return job


# ===== APPROVE =====

def testApprovedDraftIsSaved(agentService, dbSession):
    job = addWaitingJob(agentService)

    agentService.reviewJob("job900", approved=True)

    assert job.status == "done"
    saved = dbSession.get(Recommendation, job.result.recommendationId)
    assert "Reverse the fee." in saved.recommendationText
    # the decision is in the trace saved in audit_log
    details = json.loads(dbSession.get(AuditLog, job.auditId).details)
    assert details["reviews"] == [{"round": 1, "approved": True, "feedback": None}]


# ===== REJECT =====

def testRejectedDraftGoesBackToTheAgentWithTheFeedback(agentService):
    job = addWaitingJob(agentService)
    # the real runAgent would call the model: replace it on this instance and only check what it gets
    calls = []
    agentService.runAgent = lambda job, feedback: calls.append((job.jobId, feedback))

    agentService.reviewJob("job900", approved=False, feedback="Check the transactions first.")
    agentService.executor.shutdown(wait=True)

    assert calls == [("job900", "Check the transactions first.")]
    assert job.run.reviews[0]["approved"] is False
    assert job.result is None


def testRejectWithoutFeedbackIsRefused(agentService):
    job = addWaitingJob(agentService)

    with pytest.raises(InvalidInputError):
        agentService.reviewJob("job900", approved=False)

    assert job.status == "awaitingApproval"
    assert job.run.reviews == []


def testTooManyRejectionsEndTheJobWithNothingSaved(agentService, dbSession):
    job = addWaitingJob(agentService)
    # already rejected once less than the limit
    for number in range(1, agentConfig.MAX_REVIEW_ROUNDS):
        job.run.reviews.append({"round": number, "approved": False, "feedback": "Not yet."})

    agentService.reviewJob("job900", approved=False, feedback="Still wrong.")

    assert job.status == "rejected"
    assert job.result is None
    details = json.loads(dbSession.get(AuditLog, job.auditId).details)
    assert details["status"] == "rejected"
    assert len(details["reviews"]) == agentConfig.MAX_REVIEW_ROUNDS


def testOnlyAWaitingJobCanBeReviewed(agentService):
    job = addWaitingJob(agentService)
    job.status = "running"

    with pytest.raises(AgentJobNotAwaitingApprovalError):
        agentService.reviewJob("job900", approved=True)


# ===== THE AGENT SIDE =====

def testFeedbackClearsTheDraftAndIsSentToTheModel(dbSession, tmp_path):
    # buildChatModel only creates the client object, nothing is sent
    agent = InvestigationAgent(buildLookupTools(dbSession), buildChatModel("local"), "local",
                               UsageBudget(tmp_path / "usage.json", dailyLimitUsd=1.0))
    run = AgentRun(complaintId="CMP900", provider="local", model="test-model")
    run.draft = RecommendationDraft(complaintId="CMP900", recommendationText="Reverse the fee.", factsUsed=[],
                                    citedChunkIds=[], needsHumanApproval=True, confidenceScore=70)

    agent.addFeedback(run, "Check the transactions first.")

    assert run.draft is None
    assert isinstance(run.messages[-1], HumanMessage)
    assert "Check the transactions first." in run.messages[-1].content


# ===== THE ROUTE =====

@pytest.fixture
def client(agentService):
    app.dependency_overrides[getAgentService] = lambda: agentService
    yield TestClient(app)
    app.dependency_overrides.clear()


def testReviewRouteApproves(client, agentService):
    addWaitingJob(agentService)

    response = client.post("/agent/investigations/job900/review", json={"approved": True})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "done"
    assert body["result"]["recommendationId"].startswith("REC")
    assert body["run"]["reviews"][0]["approved"] is True


def testWaitingJobShowsItsDraft(client, agentService):
    addWaitingJob(agentService)

    body = client.get("/agent/investigations/job900").json()

    assert body["status"] == "awaitingApproval"
    assert body["run"]["draft"]["recommendationText"] == "Reverse the fee."


def testReviewRouteErrors(client, agentService):
    addWaitingJob(agentService)

    assert client.post("/agent/investigations/nope/review", json={"approved": True}).status_code == 404
    noFeedback = client.post("/agent/investigations/job900/review", json={"approved": False})
    assert noFeedback.status_code == 422
    assert noFeedback.json()["code"] == "VALIDATION_ERROR"

    agentService.jobs["job900"].status = "done"
    notWaiting = client.post("/agent/investigations/job900/review", json={"approved": True})
    assert notWaiting.status_code == 409
    assert notWaiting.json()["code"] == "AGENT_JOB_NOT_AWAITING_APPROVAL"
