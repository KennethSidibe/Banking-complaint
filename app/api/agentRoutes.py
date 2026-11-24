from fastapi import APIRouter, Depends, Request
from dependencies import getAgentService, getRecommendationService
from services.agentService import AgentService
from services.recommendationService import RecommendationService
from schemas.agentSchemas import AgentInvestigationBody, AgentJobResponse

router = APIRouter(prefix="/agent", tags=["agent"])

# two ways to ask the agent for a draft recommendation, same body {complaintId, analystId, provider}:
# - POST /agent/investigations answers at once with 202 + status queued, then GET /agent/investigations/{jobId}
#   is called until the status is done or failed (for a front end that shows "loading")
# - POST /agent/recommendations waits and answers with the finished job, draft included (for /docs and curl)
# both go through the same queue, so only one run at a time. When done, the draft is saved (result has the
# recommendation id and the saved text) and the run's trace is in audit_log (auditId). When failed, error says why.
#
# errors before any model call: unknown complaint -> 404 COMPLAINT_NOT_FOUND, unknown employee -> 404
# EMPLOYEE_NOT_FOUND, not an analyst -> 422 NOT_AN_ANALYST, budget used up or queue full -> 429 AGENT_BUDGET_EXCEEDED

@router.post("/investigations",
             response_model=AgentJobResponse,
             status_code=202)
def startInvestigation(body: AgentInvestigationBody,
                       request: Request,
                       recommendationService: RecommendationService = Depends(getRecommendationService),
                       agentService: AgentService = Depends(getAgentService)):
    # checked here, before any model call, so a wrong id costs nothing
    complaint = recommendationService.checkCanInvestigate(body.complaintId, body.analystId)
    return agentService.startInvestigation(complaint.complaintId, body.analystId, body.provider,
                                           getattr(request.state, "correlationId", "unknown"))

# unknown job id -> 404 AGENT_JOB_NOT_FOUND
@router.get("/investigations/{jobId}", response_model=AgentJobResponse)
def getInvestigation(jobId: str,
                     agentService: AgentService = Depends(getAgentService)):
    return agentService.getJob(jobId)

# status is done or failed, or still queued/running after WAIT_SECONDS (then use GET /agent/investigations/{jobId})
@router.post("/recommendations", response_model=AgentJobResponse)
def draftRecommendation(body: AgentInvestigationBody,
                        request: Request,
                        recommendationService: RecommendationService = Depends(getRecommendationService),
                        agentService: AgentService = Depends(getAgentService)):
    complaint = recommendationService.checkCanInvestigate(body.complaintId, body.analystId)
    return agentService.startInvestigationAndWait(complaint.complaintId, body.analystId, body.provider,
                                                  getattr(request.state, "correlationId", "unknown"))
