from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError
from dependencies import getComplaintService
from services.complaintService import ComplaintService
from schemas.complaintStatusHistorySchemas import ComplaintStatusHistoryResponse, ComplaintStatusHistoryCreateBody
from errors import InvalidInputError

router = APIRouter(prefix="/complaintStatusHistory", tags=["complaintStatusHistory"])

# a new history row means the complaint status changes, so it goes through updateComplaintStatus
# that way the complaint status and its history never disagree
# missing complaint -> 404 COMPLAINT_NOT_FOUND, bad transition -> 409 INVALID_STATUS_TRANSITION (errorHandlers.py)
@router.post("/",
             response_model=ComplaintStatusHistoryResponse,
             status_code=201)
def createComplaintStatusHistory(body:ComplaintStatusHistoryCreateBody,
                                 complaintService:ComplaintService = Depends(getComplaintService)):
    try:
        return complaintService.updateComplaintStatus(
            complaintId=body.complaintId,
            newStatus=body.newStatus,
            changedBy=body.changedBy,
            comments=body.comments
        )
    except IntegrityError:
        # changedBy is not in the db
        raise InvalidInputError(f"Employee {body.changedBy} does not exist")
