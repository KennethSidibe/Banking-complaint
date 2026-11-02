import unittest
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.databaseManager import engine
from models.models import Customer, Account, Complaint, ComplaintStatusHistory, Employee
from models.Enums import CustomerSegment, AccountType, AccountStatus, ComplaintPriority, ComplaintStatus, EmployeeRole, allowedStatusTransition

class TestCustomer(unittest.TestCase):

    def testLoadCustomers(self):
        with Session(engine) as session:
            customers = session.scalars(select(Customer)).all()

        self.assertGreater(len(customers), 0)

    def testCustomerSegment(self):
        with Session(engine) as session:
            customer = session.scalars(select(Customer)).first()

        self.assertIsInstance(customer.segment, CustomerSegment)

    def testWrongSegmentIsRejected(self):
        with self.assertRaises(ValueError):
            CustomerSegment("Gold")

class TestAccount(unittest.TestCase):

    def testLoadAccounts(self):
        with Session(engine) as session:
            accounts = session.scalars(select(Account)).all()

        self.assertGreater(len(accounts), 0)

    def testAccountTypeAndStatus(self):
        with Session(engine) as session:
            account = session.scalars(select(Account)).first()

        self.assertIsInstance(account.accountType, AccountType)
        self.assertIsInstance(account.status, AccountStatus)

    def testWrongAccountTypeIsRejected(self):
        with self.assertRaises(ValueError):
            AccountType("Crypto")

class TestComplaint(unittest.TestCase):

    def testLoadComplaints(self):
        with Session(engine) as session:
            complaints = session.scalars(select(Complaint)).all()

        self.assertGreater(len(complaints), 0)

    def testComplaintPriorityAndStatus(self):
        with Session(engine) as session:
            complaint = session.scalars(select(Complaint)).first()

        self.assertIsInstance(complaint.priority, ComplaintPriority)
        self.assertIsInstance(complaint.status, ComplaintStatus)

    def testWrongPriorityIsRejected(self):
        with self.assertRaises(ValueError):
            ComplaintPriority("Urgent")

    def testClosedComplaintCannotReopen(self):
        self.assertNotIn(ComplaintStatus.OPEN, allowedStatusTransition[ComplaintStatus.CLOSED])

class TestComplaintStatusHistory(unittest.TestCase):

    def testLoadHistory(self):
        with Session(engine) as session:
            history = session.scalars(select(ComplaintStatusHistory)).all()

        self.assertGreater(len(history), 0)

    def testHistoryNewStatus(self):
        with Session(engine) as session:
            row = session.scalars(select(ComplaintStatusHistory)).first()

        self.assertIsInstance(row.newStatus, ComplaintStatus)

    def testWrongStatusIsRejected(self):
        with self.assertRaises(ValueError):
            ComplaintStatus("DELETED")

class TestEmployee(unittest.TestCase):

    def testLoadEmployees(self):
        with Session(engine) as session:
            employees = session.scalars(select(Employee)).all()

        self.assertGreater(len(employees), 0)

    def testEmployeeRole(self):
        with Session(engine) as session:
            employee = session.scalars(select(Employee)).first()

        self.assertIsInstance(employee.role, EmployeeRole)

    def testWrongRoleIsRejected(self):
        with self.assertRaises(ValueError):
            EmployeeRole("Janitor")

if __name__ == "__main__":
    unittest.main()
