import pytest
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app import app
from database.databaseManager import engine
from dependencies import getSession
from models.models import Customer, Employee, Complaint
from models.Enums import CustomerSegment, EmployeeRole, ComplaintChannel, ComplaintCategory, ComplaintPriority, ComplaintStatus

# Integration tests: real routes, real services, real repositories, real MySQL database.
# Every test runs inside one big transaction that is rolled back at the end,
# so nothing a test writes is ever saved and every test starts from the same data.

def seedMinimumData(session):
    # ids in the 900s so they never clash with the course data (CUS001-CUS010, CMP001-CMP030, EMP001-EMP010)
    session.add(Customer(customerId="CUS900", firstName="Test", lastName="Customer",
                         segment=CustomerSegment.RETAIL, email="test.customer@email.com"))
    session.add(Employee(employeeId="EMP900", firstName="Test", lastName="Analyst",
                         email="test.analyst@bank.com", role=EmployeeRole.ANALYST))
    session.flush()
    session.add(Complaint(complaintId="CMP900", customerId="CUS900", channel=ComplaintChannel.EMAIL,
                          category=ComplaintCategory.FEE_DISPUTE, complaintText="Seeded open complaint",
                          priority=ComplaintPriority.LOW, status=ComplaintStatus.OPEN, assignedAnalystId="EMP900"))
    session.add(Complaint(complaintId="CMP901", customerId="CUS900", channel=ComplaintChannel.PHONE,
                          category=ComplaintCategory.SERVICE_DELAY, complaintText="Seeded closed complaint",
                          priority=ComplaintPriority.HIGH, status=ComplaintStatus.CLOSED, assignedAnalystId="EMP900"))
    # create_savepoint mode: this commit only ends a savepoint, the outer transaction still owns the data
    # without it, a test that rolls back after an error would also roll back the seed
    session.commit()

@pytest.fixture
def dbSession():
    try:
        connection = engine.connect()
    except OperationalError:
        pytest.skip("course MySQL database not reachable, see tests/integration/test_setup.md")

    outerTransaction = connection.begin()
    # the app's commit() becomes "release savepoint", so the outer transaction can still undo it
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    seedMinimumData(session)

    yield session

    session.close()
    outerTransaction.rollback()
    connection.close()

@pytest.fixture
def client(dbSession):
    # every request uses the test session instead of opening a real one
    def getTestSession():
        yield dbSession

    app.dependency_overrides[getSession] = getTestSession
    yield TestClient(app)
    # or the override leaks into the next test
    app.dependency_overrides = {}

# port 1 has nothing listening, like a database that is down
brokenEngine = create_engine(URL.create("mysql+pymysql", username="nobody", host="127.0.0.1", port=1, database="none"))

@pytest.fixture
def clientWithDatabaseDown():
    def getBrokenSession():
        with Session(brokenEngine) as session:
            yield session

    app.dependency_overrides[getSession] = getBrokenSession
    yield TestClient(app)
    app.dependency_overrides = {}

@pytest.fixture
def readDb(dbSession):
    # forget what the session has in memory so the next read really comes from the database
    def read(model, primaryKey):
        dbSession.expire_all()
        return dbSession.get(model, primaryKey)
    return read
