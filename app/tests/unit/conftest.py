import pytest

from models.Enums import ComplaintStatus
from repositories.complaintRepositories import ComplaintRepository
from repositories.complaintStatusHistoryRepository import ComplaintStatusHistoryRepository
from repositories.customerRepositories import CustomerRepository
from repositories.employeeRepository import EmployeeRepository
from services.customerService import CustomerService
from services.employeeService import EmployeeService
from services.complaintService import ComplaintService
from services.complaintStatusHistoryService import ComplaintStatusHistoryService
from tests.fakeData import startTestTransaction, endTestTransaction

# Real repositories on MySQL with fake data, see tests/fakeData.py

@pytest.fixture
def dbSession():
    connection, outerTransaction, session = startTestTransaction()
    yield session
    endTestTransaction(connection, outerTransaction, session)

@pytest.fixture
def readSaved(dbSession):
    # rollback throws away anything not committed, so what is still there was really saved
    def read(model, primaryKey):
        dbSession.rollback()
        return dbSession.get(model, primaryKey)
    return read

# Repository fixtures, each test gets fresh ones

@pytest.fixture
def customerRepository(dbSession):
    return CustomerRepository(dbSession)

@pytest.fixture
def employeeRepository(dbSession):
    return EmployeeRepository(dbSession)

@pytest.fixture
def complaintRepository(dbSession):
    return ComplaintRepository(dbSession)

@pytest.fixture
def historyRepository(dbSession):
    return ComplaintStatusHistoryRepository(dbSession)

# Services built on the repositories

@pytest.fixture
def customerService(customerRepository):
    return CustomerService(customerRepository)

@pytest.fixture
def employeeService(employeeRepository):
    return EmployeeService(employeeRepository)

@pytest.fixture
def historyService(historyRepository):
    return ComplaintStatusHistoryService(historyRepository)

@pytest.fixture
def complaintService(complaintRepository, historyService, customerService):
    return ComplaintService(complaintRepository, historyService, customerService)

# complaint id for each status in the fake data
# a fixture and not a plain dict: test files can't import from conftest.py
@pytest.fixture
def complaintIdForStatus():
    return {
        ComplaintStatus.OPEN: "CMP900",
        ComplaintStatus.IN_PROGRESS: "CMP901",
        ComplaintStatus.UNDER_REVIEW: "CMP902",
        ComplaintStatus.CLOSED: "CMP903",
    }
