from fastapi import APIRouter, Depends
from dependencies import getEmployeeService
from services.employeeService import EmployeeService
from schemas.employeeSchemas import EmployeeResponse, EmployeeCreateBody, EmployeeEmailUpdate

router = APIRouter(prefix="/employees", tags=["employees"])

# no try/except here: EmployeeNotFoundError is turned into a 404 by errorHandlers.py

@router.get("/", response_model=list[EmployeeResponse])
def listEmployees(employeeService:EmployeeService = Depends(getEmployeeService)):
    return employeeService.getAllEmployees()

@router.patch("/{employeeId}/email",
              response_model=EmployeeResponse)
def updateEmployeeEmail(employeeId: str, body: EmployeeEmailUpdate, employeeService: EmployeeService = Depends(getEmployeeService)):
    return employeeService.editEmployeeEmail(employeeId, body.email)

@router.post("/",
             response_model=EmployeeResponse,
             status_code=201)
def createEmployee(body:EmployeeCreateBody,
                   employeeService:EmployeeService = Depends(getEmployeeService)):
    return employeeService.createEmployee(
        firstName=body.firstName,
        lastName=body.lastName,
        email=body.email,
        role=body.role
    )
