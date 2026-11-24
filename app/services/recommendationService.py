# Saves the investigation agent's draft (Exercise 5.2.2). The agent itself only reads (its MySQL account
# can't write): this service runs on the app's normal session, after the agent has finished.
# A recommendation needs an investigation, and an investigation belongs to a human analyst, so the draft
# goes under the analyst's open investigation on the complaint, or a new one opened for them.
# Every run also leaves an audit_log row with its trace (tools, inputs, short outputs, times, tokens, cost):
# in the same commit as the recommendation when it worked, on the complaint when it failed.
import json
from decimal import Decimal

from repositories.auditLogRepository import AuditLogRepository
from repositories.investigationRepository import InvestigationRepository
from repositories.recommendationRepository import RecommendationRepository
from services.complaintService import ComplaintService
from services.employeeService import EmployeeService
from schemas.toolSchemas import PolicyChunk, RecommendationDraft
from errors import NotAnAnalystError

# audit_log.details is a TEXT column (65,535 bytes)
MAX_DETAILS_CHARS = 60_000

class RecommendationService:
    def __init__(self, investigationRepository:InvestigationRepository,
                 recommendationRepository:RecommendationRepository,
                 auditLogRepository:AuditLogRepository,
                 complaintService:ComplaintService, employeeService:EmployeeService):
        self.investigationRepository = investigationRepository
        self.recommendationRepository = recommendationRepository
        self.auditLogRepository = auditLogRepository
        self.complaintService = complaintService
        self.employeeService = employeeService

    def checkCanInvestigate(self, complaintId:str, analystId:str):
        # checked before the agent starts, so a wrong id doesn't cost a model run
        # raises COMPLAINT_NOT_FOUND / EMPLOYEE_NOT_FOUND
        complaint = self.complaintService.getComplaint(complaintId)
        if not self.employeeService.isAnalyst(analystId):
            raise NotAnAnalystError(f"Employee {analystId} is not an analyst")
        return complaint

    def saveDraft(self, analystId:str, draft:RecommendationDraft, citedChunks:list[PolicyChunk], modelName:str,
                  runDetails:dict):
        complaint = self.checkCanInvestigate(draft.complaintId, analystId)

        investigation = self.investigationRepository.getOpenInvestigation(complaint.complaintId, analystId)
        if investigation is None:
            lastInvestigationId = self.investigationRepository.getLastInvestigationId()
            investigation = self.investigationRepository.addInvestigation(
                investigationId=self.generateNewId("INV", lastInvestigationId),
                complaintId=complaint.complaintId,
                analystId=analystId,
                summary="Opened for the investigation agent's draft recommendation"
            )

        lastRecommendationId = self.recommendationRepository.getLastRecommendationId()
        recommendation = self.recommendationRepository.addRecommendation(
            recommendationId=self.generateNewId("REC", lastRecommendationId),
            investigationId=investigation.investigationId,
            text=formatRecommendationText(draft, citedChunks, modelName),
            confidenceScore=Decimal(str(round(draft.confidenceScore, 2)))
        )
        # performed_by is the analyst who launched the agent (it must be an employee), details say it was the agent
        auditLog = self.auditLogRepository.addAuditLog(
            entityName="RECOMMENDATION",
            entityId=recommendation.recommendationId,
            actionType="AGENT_RUN",
            performedBy=analystId,
            details=detailsJson(runDetails)
        )

        # the investigation, the recommendation and the trace are saved together, or not at all
        self.recommendationRepository.commitChanges()
        return investigation, recommendation, auditLog

    def saveFailedRun(self, complaintId:str, analystId:str, runDetails:dict):
        # no recommendation to attach the trace to, so it goes on the complaint
        auditLog = self.auditLogRepository.addAuditLog(
            entityName="COMPLAINT",
            entityId=complaintId,
            actionType="AGENT_RUN_FAILED",
            performedBy=analystId,
            details=detailsJson(runDetails)
        )
        self.auditLogRepository.commitChanges()
        return auditLog

    def generateNewId(self, prefix:str, lastId:str | None):
        # ids look like INV001, REC001 ...
        if lastId is None:
            return f"{prefix}001"
        number = int(lastId[len(prefix):])
        return f"{prefix}{number + 1:03d}"


def detailsJson(runDetails:dict):
    # the trace must fit in the TEXT column: drop the last steps rather than lose the whole row
    details = dict(runDetails)
    text = json.dumps(details, default=str)
    while len(text) > MAX_DETAILS_CHARS and details.get("trace"):
        details["trace"] = details["trace"][:-1]
        details["traceCut"] = True
        text = json.dumps(details, default=str)
    return text


def formatRecommendationText(draft:RecommendationDraft, citedChunks:list[PolicyChunk], modelName:str):
    # the table only has one text column, so the draft is written as labelled sections:
    # the facts, the policy and the generated text stay apart, and a reader sees it is a draft
    lines = [
        f"[{draft.label} DRAFT - must be reviewed by the analyst]",
        f"Complaint: {draft.complaintId}",
        f"Model: {modelName}",
        "",
        "Recommendation:",
        draft.recommendationText,
        "",
        "Facts used:",
    ]
    lines += [f"- {fact}" for fact in draft.factsUsed] or ["- none"]
    lines += ["", "Policy cited:"]
    lines += [f"- [{chunk.chunkId}] {chunk.sourceId} - {chunk.title}" for chunk in citedChunks] or ["- none"]
    lines += ["", f"Needs human approval: {'YES' if draft.needsHumanApproval else 'no'}"]
    return "\n".join(lines)
