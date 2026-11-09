import pytest

from models.models import Complaint
from models.Enums import ComplaintStatus
from errors import ComplaintNotFoundError, InvalidStatusTransitionError, InvalidInputError

OPEN = ComplaintStatus.OPEN
IN_PROGRESS = ComplaintStatus.IN_PROGRESS
UNDER_REVIEW = ComplaintStatus.UNDER_REVIEW
CLOSED = ComplaintStatus.CLOSED

# the only moves allowed, one step forward at a time
allowedMoves = [(OPEN, IN_PROGRESS), (IN_PROGRESS, UNDER_REVIEW), (UNDER_REVIEW, CLOSED)]
# every other pair of statuses, including staying on the same status
rejectedMoves = [(old, new) for old in ComplaintStatus for new in ComplaintStatus if (old, new) not in allowedMoves]

def moveName(move):
    return f"{move[0].value}->{move[1].value}"

# happy

@pytest.mark.parametrize("move", allowedMoves, ids=moveName)
def testAllowedMoveChangesStatusAndWritesOneHistoryRow(move, complaintService, historyRepository, complaintIdForStatus, readSaved):
    oldStatus, newStatus = move
    complaintId = complaintIdForStatus[oldStatus]

    complaintService.updateComplaintStatus(complaintId, newStatus, "EMP900")

    assert readSaved(Complaint, complaintId).status == newStatus
    history = historyRepository.getStatusHistoryByComplaintId(complaintId)
    assert [(row.oldStatus, row.newStatus) for row in history] == [(oldStatus, newStatus)]

def testStatusChangeKeepsWhoChangedItAndTheComment(complaintService, historyRepository):
    complaintService.updateComplaintStatus("CMP900", IN_PROGRESS, "EMP900", "picked up")

    row = historyRepository.getStatusHistoryByComplaintId("CMP900")[0]
    assert row.changedBy == "EMP900"
    assert row.comments == "picked up"

def testStatusGivenAsTextIsAccepted(complaintService):
    # the api sends enums, but the service also takes the plain value
    complaintService.updateComplaintStatus("CMP900", "IN_PROGRESS", "EMP900")
    assert complaintService.getComplaint("CMP900").status == IN_PROGRESS

# failure

@pytest.mark.parametrize("move", rejectedMoves, ids=moveName)
def testRejectedMoveKeepsStatusAndWritesNoHistory(move, complaintService, historyRepository, complaintIdForStatus, readSaved):
    oldStatus, newStatus = move
    complaintId = complaintIdForStatus[oldStatus]

    with pytest.raises(InvalidStatusTransitionError):
        complaintService.updateComplaintStatus(complaintId, newStatus, "EMP900")

    assert readSaved(Complaint, complaintId).status == oldStatus
    assert historyRepository.getStatusHistoryByComplaintId(complaintId) == []

@pytest.mark.parametrize("badStatus", ["DELETED", "open", ""])
def testUnknownStatusValueIsRejected(badStatus, complaintService, readSaved):
    with pytest.raises(ValueError):
        complaintService.updateComplaintStatus("CMP900", badStatus, "EMP900")

    assert readSaved(Complaint, "CMP900").status == OPEN

def testStatusChangeOnMissingComplaintIsRejected(complaintService, historyRepository):
    with pytest.raises(ComplaintNotFoundError):
        complaintService.updateComplaintStatus("NOPE", IN_PROGRESS, "EMP900")

    assert historyRepository.getStatusHistoryByComplaintId("NOPE") == []

@pytest.mark.parametrize("changedBy", ["", None])
def testStatusChangeWithoutEmployeeIsNotSaved(changedBy, complaintService, historyRepository, readSaved):
    with pytest.raises(InvalidInputError):
        complaintService.updateComplaintStatus("CMP900", IN_PROGRESS, changedBy)

    assert readSaved(Complaint, "CMP900").status == OPEN
    assert historyRepository.getStatusHistoryByComplaintId("CMP900") == []

# history service on its own: a brand new complaint (no old status) can only start as OPEN

@pytest.mark.parametrize("firstStatus", [IN_PROGRESS, UNDER_REVIEW, CLOSED])
def testFirstHistoryRowMustBeOpen(firstStatus, historyService, historyRepository):
    with pytest.raises(InvalidStatusTransitionError):
        historyService.addComplaintStatusHistory("CMP900", None, firstStatus, "EMP900")

    assert historyRepository.getStatusHistoryByComplaintId("CMP900") == []

def testFirstHistoryRowOpenIsAccepted(historyService, historyRepository):
    historyService.addComplaintStatusHistory("CMP900", None, OPEN, "EMP900")

    history = historyRepository.getStatusHistoryByComplaintId("CMP900")
    assert history[0].oldStatus is None
    assert history[0].newStatus == OPEN
