from fastapi import APIRouter, Depends
from database.databaseManager import getConnection
from services import complaintService

router = APIRouter(prefix="/complaints", tags=["complaints"])

@router.get("/")
def listComplaints(conn = Depends(getConnection)):
    return complaintService.getAllComplaints(conn)