from fastapi import APIRouter, Depends, HTTPException
from dependencies import getEmployeeService
from services.employeeService import EmployeeService
from schemas.employeeSchemas import EmployeeResponse, EmployeeCreateBody, EmployeeEmailUpdate

router = APIRouter(prefix="/employees", tags=["employees"])

@router.get("/", response_model=list[EmployeeResponse])
def listEmployees(employeeService:EmployeeService = Depends(getEmployeeService)):
    return employeeService.getAllEmployees()

@router.patch("/{employeeId}/email",
              response_model=EmployeeResponse)
def updateEmployeeEmail(employeeId: str, body: EmployeeEmailUpdate, employeeService: EmployeeService = Depends(getEmployeeService)):
    try:
        return employeeService.editEmployeeEmail(employeeId, body.email)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/",
             response_model=EmployeeResponse,
             status_code=201)
def createEmployee(body:EmployeeCreateBody,
                   employeeService:EmployeeService = Depends(getEmployeeService)):
    try:
        return employeeService.createEmployee(
            firstName=body.firstName,
            lastName=body.lastName,
            email=body.email,
            role=body.role
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
