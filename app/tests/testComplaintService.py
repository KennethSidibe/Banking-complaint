import unittest

from models.models import Complaint
from models.Enums import ComplaintCategory, ComplaintPriority, ComplaintStatus
from services.complaintService import ComplaintService

# Fake repository: keeps complaints in a dict instead of the database
class FakeComplaintRepository:

    def __init__(self):
        self.complaints = {
            "CMP001": Complaint(complaintId="CMP001", customerId="CUS001",
                                category=ComplaintCategory.FEE_DISPUTE, priority=ComplaintPriority.LOW,
                                status=ComplaintStatus.OPEN, assignedAnalystId="EMP001"),
            "CMP002": Complaint(complaintId="CMP002", customerId="CUS002",
                                category=ComplaintCategory.CARD_ISSUE, priority=ComplaintPriority.HIGH,
                                status=ComplaintStatus.CLOSED, assignedAnalystId="EMP002"),
        }
        self.committed = False

    def getComplaintById(self, complaintId):
        return self.complaints.get(complaintId)

    def getComplaints(self):
        return list(self.complaints.values())

    def updateComplaintCategory(self, complaintId, newCategory):
        self.complaints[complaintId].category = newCategory
        return 1

    def updateStatus(self, complaintId, newStatus):
        self.complaints[complaintId].status = newStatus
        return 1

    def updateAssignedAnalystId(self, complaintId, newAnalystId):
        self.complaints[complaintId].assignedAnalystId = newAnalystId
        return 1

    def commitChanges(self):
        self.committed = True

class TestComplaintService(unittest.TestCase):

    def setUp(self):
        self.repo = FakeComplaintRepository()
        self.service = ComplaintService(self.repo)

    # getting complaints

    def testGetComplaint(self):
        complaint = self.service.getComplaint("CMP001")
        self.assertEqual(complaint.customerId, "CUS001")

    def testGetMissingComplaintRaises(self):
        with self.assertRaises(ValueError):
            self.service.getComplaint("NOPE")

    def testGetAllComplaints(self):
        self.assertEqual(len(self.service.getAllComplaints()), 2)

    def testGetAllComplaintsEmptyRaises(self):
        self.repo.complaints = {}
        with self.assertRaises(ValueError):
            self.service.getAllComplaints()

    # category

    def testUpdateCategory(self):
        self.service.updateComplaintCategory("CMP001", "Card Issue")

        self.assertEqual(self.repo.complaints["CMP001"].category, ComplaintCategory.CARD_ISSUE)
        self.assertTrue(self.repo.committed)

    def testWrongCategoryIsRejected(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintCategory("CMP001", "Gold")

        self.assertFalse(self.repo.committed)

    # status flow

    def testStatusMovesForward(self):
        self.service.updateComplaintStatus("CMP001", "IN_PROGRESS")

        self.assertEqual(self.repo.complaints["CMP001"].status, ComplaintStatus.IN_PROGRESS)
        self.assertIsInstance(self.repo.complaints["CMP001"].status, ComplaintStatus)
        self.assertTrue(self.repo.committed)

    def testStatusCannotSkipSteps(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP001", "CLOSED")

        self.assertEqual(self.repo.complaints["CMP001"].status, ComplaintStatus.OPEN)
        self.assertFalse(self.repo.committed)

    def testClosedComplaintCannotReopen(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP002", "OPEN")

        self.assertFalse(self.repo.committed)

    def testWrongStatusIsRejected(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP001", "DELETED")

        self.assertFalse(self.repo.committed)

    def testStatusMissingComplaint(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("NOPE", "IN_PROGRESS")

    def testIsStatusAllowed(self):
        self.assertTrue(self.service.isStatusAllowed(ComplaintStatus.OPEN, ComplaintStatus.IN_PROGRESS))
        self.assertFalse(self.service.isStatusAllowed(ComplaintStatus.OPEN, ComplaintStatus.CLOSED))

    # analyst

    def testUpdateAnalyst(self):
        self.service.updateAssignedAnalyst("CMP001", "EMP006")

        self.assertEqual(self.repo.complaints["CMP001"].assignedAnalystId, "EMP006")
        self.assertTrue(self.repo.committed)

    def testUpdateAnalystMissingComplaint(self):
        with self.assertRaises(ValueError):
            self.service.updateAssignedAnalyst("NOPE", "EMP006")

        self.assertFalse(self.repo.committed)

if __name__ == "__main__":
    unittest.main()
