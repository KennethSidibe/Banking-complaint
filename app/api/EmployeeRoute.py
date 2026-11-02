from fastapi import APIRouter, Depends
from database.databaseManager import getConnection
from services import employeeService

router = APIRouter(prefix="/employee", tags=["employee"])

@router.get("/")
def listEmployee(conn = Depends(getConnection)):
    # return complaintService.getEmployee(conn))
    print()