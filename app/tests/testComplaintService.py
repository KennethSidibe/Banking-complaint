import unittest

from models.Enums import ComplaintCategory, ComplaintPriority, ComplaintStatus, ComplaintChannel
from repositories.complaintRepositories import ComplaintRepository
from repositories.complaintStatusHistoryRepository import ComplaintStatusHistoryRepository
from repositories.customerRepositories import CustomerRepository
from services.complaintService import ComplaintService
from services.complaintStatusHistoryService import ComplaintStatusHistoryService
from services.customerService import CustomerService
from tests.fakeData import startTestTransaction, endTestTransaction

class TestComplaintService(unittest.TestCase):

    def setUp(self):
        self.connection, self.outerTransaction, self.session = startTestTransaction()
        self.repo = ComplaintRepository(self.session)
        self.historyRepo = ComplaintStatusHistoryRepository(self.session)
        self.service = ComplaintService(self.repo, ComplaintStatusHistoryService(self.historyRepo), CustomerService(CustomerRepository(self.session)))

    def tearDown(self):
        endTestTransaction(self.connection, self.outerTransaction, self.session)

    # rollback throws away anything not committed, so what is still there was really saved
    def readSavedComplaint(self, complaintId):
        self.session.rollback()
        return self.repo.getComplaintById(complaintId)

    # getting complaints

    def testGetComplaint(self):
        complaint = self.service.getComplaint("CMP900")
        self.assertEqual(complaint.customerId, "CUS900")

    def testGetMissingComplaintRaises(self):
        with self.assertRaises(ValueError):
            self.service.getComplaint("NOPE")

    def testGetAllComplaints(self):
        complaintIds = [complaint.complaintId for complaint in self.service.getAllComplaints()]
        self.assertIn("CMP900", complaintIds)
        self.assertIn("CMP903", complaintIds)

    def testGetAllComplaintsEmptyReturnsEmptyList(self):
        # the real table is never empty, so this one method pretends it is
        self.repo.getComplaints = lambda: []
        self.assertEqual(self.service.getAllComplaints(), [])

    # creating complaints

    def testCreateComplaint(self):
        complaint = self.service.createComplaint("CUS900", ComplaintChannel.EMAIL, ComplaintCategory.FEE_DISPUTE,
                                                 "Charged twice", ComplaintPriority.HIGH, "EMP900")

        self.assertEqual(complaint.complaintId, "CMP904")
        self.assertEqual(complaint.status, ComplaintStatus.OPEN)
        self.assertIsNotNone(self.readSavedComplaint("CMP904"))

    def testCreateComplaintAddsOpenHistory(self):
        self.service.createComplaint("CUS900", ComplaintChannel.EMAIL, ComplaintCategory.FEE_DISPUTE,
                                     "Charged twice", None, "EMP900")

        rows = self.historyRepo.getStatusHistoryByComplaintId("CMP904")
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0].oldStatus)
        self.assertEqual(rows[0].newStatus, ComplaintStatus.OPEN)
        self.assertEqual(rows[0].changedBy, "EMP900")

    def testCreateComplaintUnknownCustomerIsRejected(self):
        with self.assertRaises(ValueError):
            self.service.createComplaint("NOPE", ComplaintChannel.EMAIL, ComplaintCategory.FEE_DISPUTE,
                                         "Charged twice", None, "EMP900")

        self.assertIsNone(self.readSavedComplaint("CMP904"))

    def testCreateComplaintEmptyTextIsRejected(self):
        with self.assertRaises(ValueError):
            self.service.createComplaint("CUS900", ComplaintChannel.EMAIL, ComplaintCategory.FEE_DISPUTE,
                                         "   ", None, "EMP900")

        self.assertIsNone(self.readSavedComplaint("CMP904"))

    def testFirstComplaintId(self):
        self.assertEqual(self.service.generateNewComplaintId(None), "CMP001")
        self.assertEqual(self.service.generateNewComplaintId("CMP030"), "CMP031")

    # category

    def testUpdateCategory(self):
        self.service.updateComplaintCategory("CMP900", "Card Issue")

        self.assertEqual(self.readSavedComplaint("CMP900").category, ComplaintCategory.CARD_ISSUE)

    def testWrongCategoryIsRejected(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintCategory("CMP900", "Gold")

        self.assertEqual(self.readSavedComplaint("CMP900").category, ComplaintCategory.FEE_DISPUTE)

    # status flow

    def testStatusMovesForward(self):
        self.service.updateComplaintStatus("CMP900", "IN_PROGRESS", "EMP900")

        complaint = self.readSavedComplaint("CMP900")
        self.assertEqual(complaint.status, ComplaintStatus.IN_PROGRESS)
        self.assertIsInstance(complaint.status, ComplaintStatus)

    def testStatusCannotSkipSteps(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP900", "CLOSED", "EMP900")

        self.assertEqual(self.readSavedComplaint("CMP900").status, ComplaintStatus.OPEN)

    def testClosedComplaintCannotReopen(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP903", "OPEN", "EMP900")

        self.assertEqual(self.readSavedComplaint("CMP903").status, ComplaintStatus.CLOSED)

    def testWrongStatusIsRejected(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP900", "DELETED", "EMP900")

        self.assertEqual(self.readSavedComplaint("CMP900").status, ComplaintStatus.OPEN)

    def testStatusMissingComplaint(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("NOPE", "IN_PROGRESS", "EMP900")

    def testStatusChangeAddsHistory(self):
        self.service.updateComplaintStatus("CMP900", "IN_PROGRESS", "EMP900", "picked up")

        self.session.rollback()
        rows = self.historyRepo.getStatusHistoryByComplaintId("CMP900")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].oldStatus, ComplaintStatus.OPEN)
        self.assertEqual(rows[0].newStatus, ComplaintStatus.IN_PROGRESS)
        self.assertEqual(rows[0].changedBy, "EMP900")
        self.assertEqual(rows[0].comments, "picked up")

    def testRejectedStatusAddsNoHistory(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP900", "CLOSED", "EMP900")

        self.assertEqual(len(self.historyRepo.getStatusHistoryByComplaintId("CMP900")), 0)

    def testIsStatusAllowed(self):
        self.assertTrue(self.service.isStatusAllowed(ComplaintStatus.OPEN, ComplaintStatus.IN_PROGRESS))
        self.assertFalse(self.service.isStatusAllowed(ComplaintStatus.OPEN, ComplaintStatus.CLOSED))

    # analyst

    def testUpdateAnalyst(self):
        self.service.updateAssignedAnalyst("CMP900", "EMP001")

        self.assertEqual(self.readSavedComplaint("CMP900").assignedAnalystId, "EMP001")

    def testUpdateAnalystMissingComplaint(self):
        with self.assertRaises(ValueError):
            self.service.updateAssignedAnalyst("NOPE", "EMP900")

if __name__ == "__main__":
    unittest.main()
