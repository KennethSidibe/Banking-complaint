from fastapi import APIRouter, Depends
from dependencies import getRagService
from services.ragService import RagService
from schemas.ragSchemas import RagQuestionBody, RagJobResponse

router = APIRouter(prefix="/rag", tags=["rag"])

# an answer takes from ~20 s to a few minutes, too long to wait for in one response
# so POST only starts a job (202 + status loading)
# and GET /rag/questions/{jobId} is called until the status is done or failed

@router.post("/questions",
             response_model=RagJobResponse,
             status_code=202)
def askQuestion(body: RagQuestionBody,
                ragService: RagService = Depends(getRagService)):
    return ragService.askQuestion(body.question)

# unknown job id -> 404 RAG_JOB_NOT_FOUND (errorHandlers.py)
@router.get("/questions/{jobId}", response_model=RagJobResponse)
def getQuestion(jobId: str,
                ragService: RagService = Depends(getRagService)):
    return ragService.getJob(jobId)
