from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from dependencies import getComplaintService
from services.complaintService import ComplaintService
from schemas.complaintSchemas import ComplaintResponse, ComplaintCreateBody

router = APIRouter(prefix="/complaints", tags=["complaints"])

@router.get("/", response_model=list[ComplaintResponse])
def listComplaints(complaintService:ComplaintService = Depends(getComplaintService)):
    return complaintService.getAllComplaints()

@router.post("/",
             response_model=ComplaintResponse,
             status_code=201)
def createComplaint(body:ComplaintCreateBody,
                    complaintService:ComplaintService = Depends(getComplaintService)):
    try:
        return complaintService.createComplaint(
            customerId=body.customerId,
            channel=body.channel,
            category=body.category,
            complaintText=body.complaintText,
            priority=body.priority,
            assignedAnalystId=body.assignedAnalystId
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IntegrityError:
        # customerId or assignedAnalystId is not in the db
        raise HTTPException(status_code=400, detail="Customer or analyst does not exist")
