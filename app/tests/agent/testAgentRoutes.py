import pytest
from fastapi.testclient import TestClient

from agent.usageBudget import UsageBudget
from app import app
from dependencies import buildLookupTools, buildRecommendationService, getAgentService, getSession
from models.Enums import EmployeeRole
from models.models import Employee
from services.agentService import AgentService
from tests.fakeData import endTestTransaction, startTestTransaction

# The agent routes, only the answers that come back before any model call (a 202 would start a real run,
# that is in testAgentWithModel.py). Real MySQL with tests/fakeData.py, rolled back.


@pytest.fixture
def dbSession():
    connection, outerTransaction, session = startTestTransaction()
    session.add(Employee(employeeId="EMP950", firstName="Rev", lastName="Iewer", role=EmployeeRole.REVIEWER))
    session.commit()
    yield session
    endTestTransaction(connection, outerTransaction, session)


@pytest.fixture
def agentService(dbSession, tmp_path):
    # its own budget file, so the tests never touch the real one
    return AgentService(openToolSession=lambda: dbSession, openAppSession=lambda: dbSession,
                        buildTools=buildLookupTools, buildRecommendationService=buildRecommendationService,
                        budget=UsageBudget(tmp_path / "usage.json", dailyLimitUsd=1.0))


@pytest.fixture
def client(dbSession, agentService):
    app.dependency_overrides[getSession] = lambda: dbSession
    app.dependency_overrides[getAgentService] = lambda: agentService
    yield TestClient(app)
    app.dependency_overrides.clear()


def testUnknownComplaintIs404(client, agentService):
    response = client.post("/agent/investigations", json={"complaintId": "CMP999999", "analystId": "EMP900"})

    assert response.status_code == 404
    assert response.json()["code"] == "COMPLAINT_NOT_FOUND"
    assert agentService.jobs == {}


def testUnknownAnalystIs404(client):
    response = client.post("/agent/investigations", json={"complaintId": "CMP900", "analystId": "EMP999999"})

    assert response.status_code == 404
    assert response.json()["code"] == "EMPLOYEE_NOT_FOUND"


def testNonAnalystIs422(client, agentService):
    response = client.post("/agent/investigations", json={"complaintId": "CMP900", "analystId": "EMP950"})

    assert response.status_code == 422
    assert response.json()["code"] == "NOT_AN_ANALYST"
    assert agentService.jobs == {}


def testUnknownProviderIs422(client):
    response = client.post("/agent/investigations",
                           json={"complaintId": "CMP900", "analystId": "EMP900", "provider": "gemini"})

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def testOpenAiRunIsRefusedWhenTodaysBudgetIsUsedUp(client, agentService):
    agentService.budget.add(agentService.budget.dailyLimitUsd)

    response = client.post("/agent/investigations",
                           json={"complaintId": "CMP900", "analystId": "EMP900", "provider": "openai"})

    assert response.status_code == 429
    assert response.json()["code"] == "AGENT_BUDGET_EXCEEDED"
    assert agentService.jobs == {}


def testUnknownJobIs404(client):
    response = client.get("/agent/investigations/not-a-job")

    assert response.status_code == 404
    assert response.json()["code"] == "AGENT_JOB_NOT_FOUND"


# ===== POST /agent/recommendations (waits for the draft) =====
# The runs below stop before any model call (MAX_MODEL_CALLS = 0, or the queue is busy), so no model is used.

def testRecommendationRouteRefusesANonAnalyst(client, agentService):
    response = client.post("/agent/recommendations", json={"complaintId": "CMP900", "analystId": "EMP950"})

    assert response.status_code == 422
    assert response.json()["code"] == "NOT_AN_ANALYST"
    assert agentService.jobs == {}


def testRecommendationRouteRefusesAnUnknownComplaint(client):
    response = client.post("/agent/recommendations", json={"complaintId": "CMP999999", "analystId": "EMP900"})

    assert response.status_code == 404
    assert response.json()["code"] == "COMPLAINT_NOT_FOUND"


def testRecommendationRouteWaitsForTheRunToFinish(client, monkeypatch):
    from agent import agentConfig
    # the run stops at once, before its first model call
    monkeypatch.setattr(agentConfig, "MAX_MODEL_CALLS", 0)

    response = client.post("/agent/recommendations",
                           json={"complaintId": "CMP900", "analystId": "EMP900", "provider": "local"})

    body = response.json()
    assert response.status_code == 200
    # finished in the same request, not "queued" like POST /agent/investigations
    assert body["status"] == "failed"
    assert body["error"].startswith("Stopped after 0 model calls")
    # even a failed run leaves its trace in audit_log
    assert body["auditId"] is not None


def testRecommendationRouteAnswersWithTheJobWhenItWaitedTooLong(client, agentService, monkeypatch):
    import threading
    from agent import agentConfig
    monkeypatch.setattr(agentConfig, "WAIT_SECONDS", 0.2)
    # the job still runs once the worker is free: it must stop before any model call
    monkeypatch.setattr(agentConfig, "MAX_MODEL_CALLS", 0)
    # keep the only worker busy, so the new job can't start
    release = threading.Event()
    agentService.executor.submit(release.wait)

    response = client.post("/agent/recommendations",
                           json={"complaintId": "CMP900", "analystId": "EMP900", "provider": "local"})
    release.set()

    body = response.json()
    assert response.status_code == 200
    assert body["status"] == "queued"
    # the caller keeps asking with GET
    assert client.get(f"/agent/investigations/{body['jobId']}").status_code == 200
    # let the job finish while the test transaction is still open
    agentService.executor.shutdown(wait=True)
    assert agentService.getJob(body["jobId"]).status == "failed"
