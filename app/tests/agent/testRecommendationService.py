import json
import time
from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from dependencies import buildRecommendationService
from errors import ComplaintNotFoundError, EmployeeNotFoundError, NotAnAnalystError
from models.Enums import EmployeeRole
from models.models import AuditLog, Employee, Investigation, Recommendation
from schemas.toolSchemas import PolicyChunk, RecommendationDraft
from services.recommendationService import formatRecommendationText
from tests.fakeData import endTestTransaction, startTestTransaction

# Saving the agent's draft (the part of 5.2.2 that doesn't need a model).
# Real repositories on MySQL with the fake data from tests/fakeData.py (CMP900, analyst EMP900), all rolled back.

# what AgentService.runDetails gives saveDraft, shortened
RUN_DETAILS = {"jobId": "job900", "provider": "local", "status": "done", "modelCalls": 2,
               "trace": [{"step": 1, "tool": "getComplaint", "input": {"complaintId": "CMP900"}}]}

CHUNK = PolicyChunk(number=1, chunkId="chunk900", sourceId="KB-002", title="Fee reversals",
                    text="Overdraft fees can be reversed once a year.", score=4.2)


def makeDraft(complaintId="CMP900", citedChunkIds=("chunk900",)):
    return RecommendationDraft(complaintId=complaintId,
                               recommendationText="Reverse the overdraft fee [chunk900].",
                               factsUsed=["FEE900: Overdraft fee 45.00, not reversed"],
                               citedChunkIds=list(citedChunkIds),
                               needsHumanApproval=True,
                               confidenceScore=82.456)


@pytest.fixture
def dbSession():
    connection, outerTransaction, session = startTestTransaction()
    session.add(Employee(employeeId="EMP950", firstName="Rev", lastName="Iewer", role=EmployeeRole.REVIEWER))
    session.commit()
    yield session
    endTestTransaction(connection, outerTransaction, session)


@pytest.fixture
def service(dbSession):
    return buildRecommendationService(dbSession)


# ===== BEFORE THE AGENT STARTS =====

def testCheckCanInvestigateReturnsTheComplaint(service):
    complaint = service.checkCanInvestigate("cmp900", "EMP900")

    # lookups are case-insensitive, the real id comes back
    assert complaint.complaintId == "CMP900"


def testUnknownComplaintIsRefused(service):
    with pytest.raises(ComplaintNotFoundError):
        service.checkCanInvestigate("CMP999999", "EMP900")


def testUnknownEmployeeIsRefused(service):
    with pytest.raises(EmployeeNotFoundError):
        service.checkCanInvestigate("CMP900", "EMP999999")


def testOnlyAnAnalystCanAskForADraft(service):
    with pytest.raises(NotAnAnalystError):
        service.checkCanInvestigate("CMP900", "EMP950")


# ===== SAVING =====

def testSaveOpensAnInvestigationWhenTheAnalystHasNone(service, dbSession):
    lastInvestigationId = service.investigationRepository.getLastInvestigationId()

    investigation, recommendation, _ = service.saveDraft("EMP900", makeDraft(), [CHUNK], "test-model", RUN_DETAILS)

    assert investigation.investigationId == service.generateNewId("INV", lastInvestigationId)
    assert investigation.complaintId == "CMP900"
    assert investigation.analystId == "EMP900"
    assert investigation.completedAt is None
    assert recommendation.investigationId == investigation.investigationId
    assert recommendation.confidenceScore == Decimal("82.46")


def testSaveReusesTheAnalystsOpenInvestigation(service, dbSession):
    dbSession.add(Investigation(investigationId="INV950", complaintId="CMP900", analystId="EMP900",
                                startedAt=datetime(2026, 1, 1)))
    dbSession.commit()

    investigation, recommendation, _ = service.saveDraft("EMP900", makeDraft(), [CHUNK], "test-model", RUN_DETAILS)

    assert investigation.investigationId == "INV950"
    assert recommendation.investigationId == "INV950"


def testSaveDoesNotReuseACompletedInvestigation(service, dbSession):
    dbSession.add(Investigation(investigationId="INV950", complaintId="CMP900", analystId="EMP900",
                                startedAt=datetime(2026, 1, 1), completedAt=datetime(2026, 1, 2)))
    dbSession.commit()

    investigation, _, _ = service.saveDraft("EMP900", makeDraft(), [CHUNK], "test-model", RUN_DETAILS)

    assert investigation.investigationId != "INV950"


def testTwoDraftsGetTwoRecommendations(service, dbSession):
    _, first, _ = service.saveDraft("EMP900", makeDraft(), [CHUNK], "test-model", RUN_DETAILS)
    _, second, _ = service.saveDraft("EMP900", makeDraft(), [CHUNK], "test-model", RUN_DETAILS)

    assert first.recommendationId != second.recommendationId
    assert first.investigationId == second.investigationId
    saved = dbSession.scalars(select(Recommendation).where(Recommendation.investigationId == first.investigationId)).all()
    assert len(saved) == 2


def testSaveRefusesANonAnalyst(service, dbSession):
    with pytest.raises(NotAnAnalystError):
        service.saveDraft("EMP950", makeDraft(), [CHUNK], "test-model", RUN_DETAILS)

    assert not dbSession.new


# ===== THE SAVED TEXT =====

def testTextKeepsFactsPolicyAndGeneratedTextApart():
    text = formatRecommendationText(makeDraft(), [CHUNK], "test-model")

    assert text.startswith("[System-generated DRAFT")
    assert "Recommendation:\nReverse the overdraft fee [chunk900]." in text
    assert "Facts used:\n- FEE900: Overdraft fee 45.00, not reversed" in text
    assert "Policy cited:\n- [chunk900] KB-002 - Fee reversals" in text
    assert "Needs human approval: YES" in text
    assert "Model: test-model" in text


def testTextSaysNoneWhenNothingIsCited():
    text = formatRecommendationText(makeDraft(citedChunkIds=()), [], "test-model")

    assert "Policy cited:\n- none" in text


# ===== AGENT SERVICE: SAVING A FINISHED RUN =====

def testAFinishedRunIsSavedAndTheJobIsDone(dbSession, tmp_path):
    # the end of AgentService.runJob, without the model: a run that already has its draft.
    # openAppSession closes the session like the app does, the ids must still be readable after
    # (the first real run failed here with DetachedInstanceError, 2026-11-19)
    from agent.investigationAgent import AgentRun
    from agent.usageBudget import UsageBudget
    from services.agentService import AgentJob, AgentService

    agentService = AgentService(openToolSession=lambda: dbSession, openAppSession=lambda: dbSession,
                                buildTools=None, buildRecommendationService=buildRecommendationService,
                                budget=UsageBudget(tmp_path / "usage.json", dailyLimitUsd=1.0))
    job = AgentJob(jobId="job900", complaintId="CMP900", analystId="EMP900", provider="local")
    job.run = AgentRun(complaintId="CMP900", provider="local", model="test-model")
    job.run.chunksSeen["chunk900"] = CHUNK
    job.run.draft = makeDraft()

    agentService.saveResult(job, time.perf_counter())

    assert job.status == "done"
    assert job.result.recommendationId.startswith("REC")
    # the trace is in audit_log, on the recommendation
    auditLog = dbSession.get(AuditLog, job.auditId)
    assert auditLog.entityId == job.result.recommendationId
    assert json.loads(auditLog.details)["jobId"] == "job900"
    saved = dbSession.get(Recommendation, job.result.recommendationId)
    assert saved.investigationId == job.result.investigationId
    assert "[chunk900] KB-002 - Fee reversals" in saved.recommendationText


# ===== THE TRACE IN AUDIT_LOG =====

def testSaveDraftWritesTheTraceInTheSameCommit(service, dbSession):
    _, recommendation, auditLog = service.saveDraft("EMP900", makeDraft(), [CHUNK], "test-model", RUN_DETAILS)

    saved = dbSession.get(AuditLog, auditLog.auditId)
    assert saved.entityName == "RECOMMENDATION"
    assert saved.entityId == recommendation.recommendationId
    assert saved.actionType == "AGENT_RUN"
    assert saved.performedBy == "EMP900"
    assert json.loads(saved.details)["trace"][0]["tool"] == "getComplaint"


def testAFailedRunIsSavedOnTheComplaint(service, dbSession):
    auditLog = service.saveFailedRun("CMP900", "EMP900", {**RUN_DETAILS, "status": "failed", "error": "Stopped"})

    saved = dbSession.get(AuditLog, auditLog.auditId)
    assert saved.entityName == "COMPLAINT"
    assert saved.entityId == "CMP900"
    assert saved.actionType == "AGENT_RUN_FAILED"
    assert json.loads(saved.details)["error"] == "Stopped"
    # nothing else is written for a failed run
    assert service.investigationRepository.getOpenInvestigation("CMP900", "EMP900") is None


def testATraceTooLongForTheColumnLosesItsLastSteps():
    from services.recommendationService import MAX_DETAILS_CHARS, detailsJson
    longTrace = [{"step": number, "output": "x" * 1000} for number in range(100)]

    text = detailsJson({"jobId": "job900", "trace": longTrace})

    assert len(text) <= MAX_DETAILS_CHARS
    details = json.loads(text)
    assert details["traceCut"] is True
    assert details["trace"][0]["step"] == 0


def testAFailedJobKeepsItsTraceInAuditLog(dbSession, tmp_path):
    # the end of AgentService.runJob for a run that stopped, without the model
    from agent.investigationAgent import AgentRun, TraceStep
    from agent.usageBudget import UsageBudget
    from services.agentService import AgentJob, AgentService

    agentService = AgentService(openToolSession=lambda: dbSession, openAppSession=lambda: dbSession,
                                buildTools=None, buildRecommendationService=buildRecommendationService,
                                budget=UsageBudget(tmp_path / "usage.json", dailyLimitUsd=1.0))
    job = AgentJob(jobId="job901", complaintId="CMP900", analystId="EMP900", provider="local",
                   status="failed", error="Stopped after 10 model calls without a draft")
    job.run = AgentRun(complaintId="CMP900", provider="local", model="test-model")
    job.run.trace.append(TraceStep(step=1, tool="getComplaint", input={"complaintId": "CMP900"},
                                   output="{}", seconds=0.1))

    agentService.saveFailedRun(job, time.perf_counter())

    details = json.loads(dbSession.get(AuditLog, job.auditId).details)
    assert details["status"] == "failed"
    assert details["error"].startswith("Stopped after 10")
    assert details["trace"][0]["tool"] == "getComplaint"
