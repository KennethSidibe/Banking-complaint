import unittest

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from database.databaseManager import engine
from models.models import Customer, Employee, Complaint
from models.Enums import CustomerSegment, EmployeeRole, ComplaintChannel, ComplaintCategory, ComplaintPriority, ComplaintStatus

# Tests use the real repository classes on the real MySQL database, with the fake data below.
# Every test runs inside one big transaction that is rolled back at the end,
# so nothing a test writes is ever saved and every test starts from the same data.

def startTestTransaction():
    try:
        connection = engine.connect()
    except OperationalError:
        raise unittest.SkipTest("course MySQL database not reachable, see tests/integration/test_setup.md")

    outerTransaction = connection.begin()
    # the service's commit() becomes "release savepoint", so the outer transaction can still undo it
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    addFakeData(session)
    return connection, outerTransaction, session

def endTestTransaction(connection, outerTransaction, session):
    session.close()
    outerTransaction.rollback()
    connection.close()

def makeComplaint(complaintId, status):
    return Complaint(complaintId=complaintId, customerId="CUS900", channel=ComplaintChannel.EMAIL,
                     category=ComplaintCategory.FEE_DISPUTE, complaintText="Charged twice",
                     priority=ComplaintPriority.LOW, status=status, assignedAnalystId="EMP900")

def addFakeData(session):
    # ids in the 900s so they never clash with the course data
    # so the next new ids are CUS901, EMP901 and CMP904
    session.add(Customer(customerId="CUS900", firstName="William", lastName="Test",
                         segment=CustomerSegment.RETAIL, email="old@email.com"))
    session.add(Employee(employeeId="EMP900", firstName="Ana", lastName="Lyst",
                         email="ana@bank.com", role=EmployeeRole.ANALYST))
    session.flush()
    # one complaint in every status
    session.add(makeComplaint("CMP900", ComplaintStatus.OPEN))
    session.add(makeComplaint("CMP901", ComplaintStatus.IN_PROGRESS))
    session.add(makeComplaint("CMP902", ComplaintStatus.UNDER_REVIEW))
    session.add(makeComplaint("CMP903", ComplaintStatus.CLOSED))
    # only ends a savepoint, a test that rolls back keeps this data
    session.commit()
