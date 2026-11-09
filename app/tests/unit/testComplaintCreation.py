import pytest

from models.models import Complaint
from models.Enums import ComplaintCategory, ComplaintChannel, ComplaintPriority, ComplaintStatus
from errors import CustomerNotFoundError, InvalidInputError, ComplaintNotFoundError

def createComplaint(complaintService, customerId="CUS900", complaintText="Charged twice",
                    priority=ComplaintPriority.HIGH, assignedAnalystId="EMP900"):
    return complaintService.createComplaint(customerId, ComplaintChannel.EMAIL, ComplaintCategory.FEE_DISPUTE,
                                            complaintText, priority, assignedAnalystId)

# happy

def testNewComplaintStartsOpenAndIsSaved(complaintService, readSaved):
    complaint = createComplaint(complaintService)

    assert complaint.status == ComplaintStatus.OPEN
    assert readSaved(Complaint, complaint.complaintId).complaintText == "Charged twice"

def testNewComplaintGetsAnOpenHistoryRow(complaintService, historyRepository):
    complaint = createComplaint(complaintService)

    history = historyRepository.getStatusHistoryByComplaintId(complaint.complaintId)
    assert len(history) == 1
    assert history[0].oldStatus is None
    assert history[0].newStatus == ComplaintStatus.OPEN
    assert history[0].changedBy == "EMP900"

def testPriorityIsOptional(complaintService):
    complaint = createComplaint(complaintService, priority=None)
    assert complaint.priority is None

def testGetComplaintsReturnsEveryComplaint(complaintService):
    complaintIds = [complaint.complaintId for complaint in complaintService.getAllComplaints()]
    for complaintId in ["CMP900", "CMP901", "CMP902", "CMP903"]:
        assert complaintId in complaintIds

# boundary: id generation

@pytest.mark.parametrize("lastId, newId", [
    (None, "CMP001"),
    ("CMP004", "CMP005"),
    ("CMP009", "CMP010"),
    ("CMP099", "CMP100"),
    ("CMP998", "CMP999"),
    ("CMP999", "CMP1000"),
])
def testNextComplaintIdFollowsTheLastOne(lastId, newId, complaintService):
    assert complaintService.generateNewComplaintId(lastId) == newId

def testNoComplaintsGivesAnEmptyList(complaintService, complaintRepository):
    # the real table is never empty, so this one method pretends it is
    complaintRepository.getComplaints = lambda: []
    assert complaintService.getAllComplaints() == []

# failure: validation and missing customer

@pytest.mark.parametrize("emptyText", ["", " ", "\n\t "])
def testEmptyComplaintTextIsRejectedAndNothingIsSaved(emptyText, complaintService, historyRepository, readSaved):
    with pytest.raises(InvalidInputError):
        createComplaint(complaintService, complaintText=emptyText)

    assert readSaved(Complaint, "CMP904") is None
    assert historyRepository.getStatusHistoryByComplaintId("CMP904") == []

def testComplaintForMissingCustomerIsRejectedAndNothingIsSaved(complaintService, historyRepository, readSaved):
    with pytest.raises(CustomerNotFoundError):
        createComplaint(complaintService, customerId="NOPE")

    assert readSaved(Complaint, "CMP904") is None
    assert historyRepository.getStatusHistoryByComplaintId("CMP904") == []

def testComplaintWithoutAnalystIsNotCommitted(complaintService, historyRepository, readSaved):
    # the first history row needs who opened it, the analyst is used for that
    with pytest.raises(InvalidInputError):
        createComplaint(complaintService, assignedAnalystId="")

    assert readSaved(Complaint, "CMP904") is None
    assert historyRepository.getStatusHistoryByComplaintId("CMP904") == []

def testMissingComplaintIsReported(complaintService):
    with pytest.raises(ComplaintNotFoundError):
        complaintService.getComplaint("NOPE")
