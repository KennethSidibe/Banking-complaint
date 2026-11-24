from fastapi import APIRouter, Depends, Request
from dependencies import getRagService
from services.ragService import RagService
from schemas.ragSchemas import RagQuestionBody, RagJobResponse

router = APIRouter(prefix="/rag", tags=["rag"])

# two ways to ask:
# - POST /rag/questions answers at once with 202 + status loading, then GET /rag/questions/{jobId}
#   is called until the status is done or failed (for a front end that shows "loading")
# - POST /rag/answers waits and answers with the finished job in one response (for /docs and curl)
# both go through the same queue, so only one question runs at a time

@router.post("/questions",
             response_model=RagJobResponse,
             status_code=202)
def askQuestion(body: RagQuestionBody,
                request: Request,
                ragService: RagService = Depends(getRagService)):
    return ragService.askQuestion(body.question, getattr(request.state, "correlationId", "unknown"))

# unknown job id -> 404 RAG_JOB_NOT_FOUND (errorHandlers.py)
@router.get("/questions/{jobId}", response_model=RagJobResponse)
def getQuestion(jobId: str,
                ragService: RagService = Depends(getRagService)):
    return ragService.getJob(jobId)

# status is done or failed, or still loading after 5 minutes (then use GET /rag/questions/{jobId})
@router.post("/answers", response_model=RagJobResponse)
def askQuestionAndWait(body: RagQuestionBody,
                       request: Request,
                       ragService: RagService = Depends(getRagService)):
    return ragService.askQuestionAndWait(body.question, getattr(request.state, "correlationId", "unknown"))
