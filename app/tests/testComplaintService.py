import unittest

from models.models import Complaint
from models.Enums import ComplaintCategory, ComplaintPriority, ComplaintStatus, ComplaintChannel
from services.complaintService import ComplaintService
from services.complaintStatusHistoryService import ComplaintStatusHistoryService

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

    def getLastComplaintId(self):
        if len(self.complaints) == 0:
            return None
        return max(self.complaints.keys())

    def addComplaint(self, complaintId, customerId, channel, category, complaintText, priority, status, assignedAnalystId):
        complaint = Complaint(complaintId=complaintId, customerId=customerId, channel=channel,
                              category=category, complaintText=complaintText, priority=priority,
                              status=status, assignedAnalystId=assignedAnalystId)
        self.complaints[complaintId] = complaint
        return complaint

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

# Fake history repository: keeps history rows in a list
class FakeComplaintStatusHistoryRepository:

    def __init__(self):
        self.rows = []
        self.committed = False

    def addStatusHistory(self, complaintId, oldStatus, newStatus, changedBy, comments=None):
        row = {"complaintId": complaintId, "oldStatus": oldStatus, "newStatus": newStatus,
               "changedBy": changedBy, "comments": comments}
        self.rows.append(row)
        return row

    def commitChanges(self):
        self.committed = True

class TestComplaintService(unittest.TestCase):

    def setUp(self):
        self.repo = FakeComplaintRepository()
        self.historyRepo = FakeComplaintStatusHistoryRepository()
        self.service = ComplaintService(self.repo, ComplaintStatusHistoryService(self.historyRepo))

    # getting complaints

    def testGetComplaint(self):
        complaint = self.service.getComplaint("CMP001")
        self.assertEqual(complaint.customerId, "CUS001")

    def testGetMissingComplaintRaises(self):
        with self.assertRaises(ValueError):
            self.service.getComplaint("NOPE")

    def testGetAllComplaints(self):
        self.assertEqual(len(self.service.getAllComplaints()), 2)

    def testGetAllComplaintsEmptyReturnsEmptyList(self):
        self.repo.complaints = {}
        self.assertEqual(self.service.getAllComplaints(), [])

    # creating complaints

    def testCreateComplaint(self):
        complaint = self.service.createComplaint("CUS001", ComplaintChannel.EMAIL, ComplaintCategory.FEE_DISPUTE,
                                                 "Charged twice", ComplaintPriority.HIGH, "EMP001")

        self.assertEqual(complaint.complaintId, "CMP003")
        self.assertEqual(complaint.status, ComplaintStatus.OPEN)
        self.assertTrue(self.repo.committed)

    def testCreateComplaintAddsOpenHistory(self):
        self.service.createComplaint("CUS001", ComplaintChannel.EMAIL, ComplaintCategory.FEE_DISPUTE,
                                     "Charged twice", None, "EMP001")

        self.assertEqual(len(self.historyRepo.rows), 1)
        row = self.historyRepo.rows[0]
        self.assertEqual(row["complaintId"], "CMP003")
        self.assertIsNone(row["oldStatus"])
        self.assertEqual(row["newStatus"], ComplaintStatus.OPEN)
        self.assertEqual(row["changedBy"], "EMP001")

    def testCreateComplaintEmptyTextIsRejected(self):
        with self.assertRaises(ValueError):
            self.service.createComplaint("CUS001", ComplaintChannel.EMAIL, ComplaintCategory.FEE_DISPUTE,
                                         "   ", None, "EMP001")

        self.assertNotIn("CMP003", self.repo.complaints)
        self.assertFalse(self.repo.committed)

    def testFirstComplaintId(self):
        self.assertEqual(self.service.generateNewComplaintId(None), "CMP001")
        self.assertEqual(self.service.generateNewComplaintId("CMP030"), "CMP031")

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
        self.service.updateComplaintStatus("CMP001", "IN_PROGRESS", "EMP001")

        self.assertEqual(self.repo.complaints["CMP001"].status, ComplaintStatus.IN_PROGRESS)
        self.assertIsInstance(self.repo.complaints["CMP001"].status, ComplaintStatus)
        self.assertTrue(self.repo.committed)

    def testStatusCannotSkipSteps(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP001", "CLOSED", "EMP001")

        self.assertEqual(self.repo.complaints["CMP001"].status, ComplaintStatus.OPEN)
        self.assertFalse(self.repo.committed)

    def testClosedComplaintCannotReopen(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP002", "OPEN", "EMP001")

        self.assertFalse(self.repo.committed)

    def testWrongStatusIsRejected(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP001", "DELETED", "EMP001")

        self.assertFalse(self.repo.committed)

    def testStatusMissingComplaint(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("NOPE", "IN_PROGRESS", "EMP001")

    def testStatusChangeAddsHistory(self):
        self.service.updateComplaintStatus("CMP001", "IN_PROGRESS", "EMP001", "picked up")

        self.assertEqual(len(self.historyRepo.rows), 1)
        row = self.historyRepo.rows[0]
        self.assertEqual(row["oldStatus"], ComplaintStatus.OPEN)
        self.assertEqual(row["newStatus"], ComplaintStatus.IN_PROGRESS)
        self.assertEqual(row["changedBy"], "EMP001")
        self.assertEqual(row["comments"], "picked up")
        self.assertTrue(self.historyRepo.committed)

    def testRejectedStatusAddsNoHistory(self):
        with self.assertRaises(ValueError):
            self.service.updateComplaintStatus("CMP001", "CLOSED", "EMP001")

        self.assertEqual(len(self.historyRepo.rows), 0)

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
