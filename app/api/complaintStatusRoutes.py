from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from dependencies import getComplaintService
from services.complaintService import ComplaintService
from schemas.complaintStatusHistorySchemas import ComplaintStatusHistoryResponse, ComplaintStatusHistoryCreateBody

router = APIRouter(prefix="/complaintStatusHistory", tags=["complaintStatusHistory"])

# a new history row means the complaint status changes, so it goes through updateComplaintStatus
# that way the complaint status and its history never disagree
@router.post("/",
             response_model=ComplaintStatusHistoryResponse,
             status_code=201)
def createComplaintStatusHistory(body:ComplaintStatusHistoryCreateBody,
                                 complaintService:ComplaintService = Depends(getComplaintService)):
    try:
        complaintService.getComplaint(body.complaintId)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    try:
        return complaintService.updateComplaintStatus(
            complaintId=body.complaintId,
            newStatus=body.newStatus,
            changedBy=body.changedBy,
            comments=body.comments
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IntegrityError:
        # changedBy is not in the db
        raise HTTPException(status_code=400, detail=f"Employee {body.changedBy} does not exist")
