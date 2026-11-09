import pytest
from sqlalchemy import select

from models.models import Complaint, ComplaintStatusHistory

historyFields = {"historyId", "complaintId", "oldStatus", "newStatus", "changedBy", "changedAt", "comments"}

def changeStatus(client, complaintId, newStatus, changedBy="EMP900", comments=None):
    return client.post("/complaintStatusHistory/", json={"complaintId": complaintId, "newStatus": newStatus,
                                                         "changedBy": changedBy, "comments": comments})

def historyFor(dbSession, complaintId):
    dbSession.expire_all()
    return dbSession.scalars(select(ComplaintStatusHistory)
                             .where(ComplaintStatusHistory.complaintId == complaintId)
                             .order_by(ComplaintStatusHistory.historyId)).all()

# positive

def testValidStatusChangeIsSavedWithHistory(client, dbSession, readDb):
    response = changeStatus(client, "CMP900", "IN_PROGRESS", comments="picked up")

    assert response.status_code == 201
    body = response.json()
    assert set(body.keys()) == historyFields
    assert (body["oldStatus"], body["newStatus"]) == ("OPEN", "IN_PROGRESS")

    assert readDb(Complaint, "CMP900").status.value == "IN_PROGRESS"
    history = historyFor(dbSession, "CMP900")
    assert [(row.oldStatus.value, row.newStatus.value, row.comments) for row in history] == [("OPEN", "IN_PROGRESS", "picked up")]

def testComplaintCanGoAllTheWayToClosed(client, dbSession, readDb):
    for newStatus in ["IN_PROGRESS", "UNDER_REVIEW", "CLOSED"]:
        assert changeStatus(client, "CMP900", newStatus).status_code == 201

    assert readDb(Complaint, "CMP900").status.value == "CLOSED"
    assert len(historyFor(dbSession, "CMP900")) == 3

# negative

@pytest.mark.parametrize("complaintId, newStatus", [
    ("CMP901", "OPEN"),         # closed complaint cannot reopen
    ("CMP900", "CLOSED"),       # cannot skip steps
    ("CMP900", "OPEN"),         # cannot "move" to the same status
])
def testInvalidTransitionIs409AndChangesNothing(complaintId, newStatus, client, dbSession, readDb):
    statusBefore = readDb(Complaint, complaintId).status

    response = changeStatus(client, complaintId, newStatus)

    assert response.status_code == 409
    assert response.json()["code"] == "INVALID_STATUS_TRANSITION"
    assert readDb(Complaint, complaintId).status == statusBefore
    assert historyFor(dbSession, complaintId) == []

def testStatusChangeOfMissingComplaintIs404(client):
    response = changeStatus(client, "NOPE", "IN_PROGRESS")

    assert response.status_code == 404
    assert response.json()["code"] == "COMPLAINT_NOT_FOUND"

def testUnknownStatusValueIs422(client):
    response = changeStatus(client, "CMP900", "DELETED")

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"

def testUnknownEmployeeIs422AndStatusIsNotChanged(client, dbSession, readDb):
    # the status update runs first, then the history insert fails on the employee foreign key
    # both must be undone together, the complaint cannot stay IN_PROGRESS without a history row
    response = changeStatus(client, "CMP900", "IN_PROGRESS", changedBy="EMP999")

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
    dbSession.rollback()
    assert readDb(Complaint, "CMP900").status.value == "OPEN"
    assert historyFor(dbSession, "CMP900") == []
