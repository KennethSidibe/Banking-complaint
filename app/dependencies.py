from fastapi import Depends
from sqlalchemy.orm import Session
from database.databaseManager import engine
from repositories.customerRepositories import CustomerRepository
from repositories.complaintRepositories import ComplaintRepository
from repositories.complaintStatusHistoryRepository import ComplaintStatusHistoryRepository
from repositories.employeeRepository import EmployeeRepository
from services.customerService import CustomerService
from services.complaintService import ComplaintService
from services.complaintStatusHistoryService import ComplaintStatusHistoryService
from services.employeeService import EmployeeService
from services.ragService import RagService

# one RagService for the whole app, not one per request like the others:
# it keeps the jobs and the loaded models between requests
ragService = RagService()

def getSession():
    with Session(engine) as session:
        yield session

def getCustomerService(session: Session = Depends(getSession)):
    return CustomerService(CustomerRepository(session))

def getEmployeeService(session: Session = Depends(getSession)):
    return EmployeeService(EmployeeRepository(session))

def getComplaintStatusHistoryService(session: Session = Depends(getSession)):
    return ComplaintStatusHistoryService(ComplaintStatusHistoryRepository(session))

def getComplaintService(session: Session = Depends(getSession),
                        complaintStatusHistoryService: ComplaintStatusHistoryService = Depends(getComplaintStatusHistoryService),
                        customerService: CustomerService = Depends(getCustomerService)):
    return ComplaintService(ComplaintRepository(session), complaintStatusHistoryService, customerService)

def getRagService():
    return ragService
