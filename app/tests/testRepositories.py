import unittest
from sqlalchemy.orm import Session

from database.databaseManager import engine
from repositories.customerRepositories import CustomerRepository
from repositories.complaintRepositories import ComplaintRepository
from models.Enums import CustomerSegment, ComplaintCategory, ComplaintStatus

# These tests use the real database.
# Every change is undone in tearDown with rollback, never call commitChanges here.

class TestCustomerRepository(unittest.TestCase):

    def setUp(self):
        self.session = Session(engine)
        self.repo = CustomerRepository(self.session)

    def tearDown(self):
        self.session.rollback()
        self.session.close()

    def testGetByIdFindsCustomer(self):
        customer = self.repo.getById("CUS001")
        self.assertEqual(customer.customerId, "CUS001")

    def testGetByIdMissingReturnsNone(self):
        self.assertIsNone(self.repo.getById("NOPE"))

    def testUpdateEmail(self):
        result = self.repo.updateCustomerEmail("CUS001", "test.change@example.com")

        self.assertEqual(result, 1)
        self.assertEqual(self.repo.getById("CUS001").email, "test.change@example.com")

    def testUpdateEmailMissingCustomer(self):
        result = self.repo.updateCustomerEmail("NOPE", "test.change@example.com")
        self.assertEqual(result, 0)

    def testEditSegment(self):
        result = self.repo.editCustomerSegment("CUS001", CustomerSegment.PREMIER)

        self.assertEqual(result, 1)
        self.assertEqual(self.repo.getById("CUS001").segment, CustomerSegment.PREMIER)

class TestComplaintRepository(unittest.TestCase):

    def setUp(self):
        self.session = Session(engine)
        self.repo = ComplaintRepository(self.session)

    def tearDown(self):
        self.session.rollback()
        self.session.close()

    def testGetComplaintById(self):
        complaint = self.repo.getComplaintById("CMP001")
        self.assertEqual(complaint.complaintId, "CMP001")

    def testGetComplaintByIdMissingReturnsNone(self):
        self.assertIsNone(self.repo.getComplaintById("NOPE"))

    def testGetComplaints(self):
        complaints = self.repo.getComplaints()
        self.assertGreater(len(complaints), 0)

    def testUpdateCategory(self):
        result = self.repo.updateComplaintCategory("CMP001", ComplaintCategory.CARD_ISSUE)

        self.assertEqual(result, 1)
        self.assertEqual(self.repo.getComplaintById("CMP001").category, ComplaintCategory.CARD_ISSUE)

    def testUpdateStatus(self):
        result = self.repo.updateStatus("CMP001", ComplaintStatus.IN_PROGRESS)

        self.assertEqual(result, 1)
        self.assertEqual(self.repo.getComplaintById("CMP001").status, ComplaintStatus.IN_PROGRESS)

    def testUpdateAnalyst(self):
        result = self.repo.updateAssignedAnalystId("CMP001", "EMP002")

        self.assertEqual(result, 1)
        self.assertEqual(self.repo.getComplaintById("CMP001").assignedAnalystId, "EMP002")

    def testUpdateMissingComplaint(self):
        result = self.repo.updateStatus("NOPE", ComplaintStatus.IN_PROGRESS)
        self.assertEqual(result, 0)

if __name__ == "__main__":
    unittest.main()
