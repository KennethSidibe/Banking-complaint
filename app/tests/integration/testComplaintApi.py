from sqlalchemy import select

from models.models import Complaint, ComplaintStatusHistory

complaintFields = {"complaintId", "customerId", "receivedAt", "channel", "category", "complaintText",
                   "priority", "status", "assignedAnalystId"}

def newComplaintBody(**changes):
    body = {"customerId": "CUS900", "channel": "Email", "category": "Fee Dispute",
            "complaintText": "Charged twice for the same payment", "priority": "High", "assignedAnalystId": "EMP900"}
    body.update(changes)
    return body

def countComplaintsFor(dbSession, customerId):
    dbSession.expire_all()
    return len(dbSession.scalars(select(Complaint).where(Complaint.customerId == customerId)).all())

# positive

def testCreateSavesTheComplaintAndItsOpenHistoryRow(client, dbSession, readDb):
    response = client.post("/complaints/", json=newComplaintBody())

    assert response.status_code == 201
    body = response.json()
    assert set(body.keys()) == complaintFields
    assert body["status"] == "OPEN"

    saved = readDb(Complaint, body["complaintId"])
    assert saved.customerId == "CUS900"
    assert saved.status.value == "OPEN"

    history = dbSession.scalars(select(ComplaintStatusHistory)
                                .where(ComplaintStatusHistory.complaintId == body["complaintId"])).all()
    assert [(row.oldStatus, row.newStatus.value, row.changedBy) for row in history] == [(None, "OPEN", "EMP900")]

def testListIncludesTheSeededComplaints(client):
    response = client.get("/complaints/")

    assert response.status_code == 200
    ids = [complaint["complaintId"] for complaint in response.json()]
    assert "CMP900" in ids
    assert "CMP901" in ids

# negative

def testCreateForMissingCustomerIs404AndSavesNothing(client, dbSession):
    response = client.post("/complaints/", json=newComplaintBody(customerId="NOPE"))

    assert response.status_code == 404
    assert response.json()["code"] == "CUSTOMER_NOT_FOUND"
    assert countComplaintsFor(dbSession, "NOPE") == 0

def testCreateWithMissingFieldsIs422(client):
    response = client.post("/complaints/", json={"customerId": "CUS900"})

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"

def testCreateWithUnknownChannelIs422(client):
    response = client.post("/complaints/", json=newComplaintBody(channel="Fax"))

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"

def testCreateWithEmptyTextIs422AndSavesNothing(client, dbSession):
    response = client.post("/complaints/", json=newComplaintBody(complaintText="   "))

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert countComplaintsFor(dbSession, "CUS900") == 2

def testCreateWithUnknownAnalystIs422AndSavesNothing(client, dbSession):
    # the db foreign key refuses the analyst, so the complaint and the history row must both be gone
    response = client.post("/complaints/", json=newComplaintBody(assignedAnalystId="EMP999"))

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"
    # the failed insert left the session needing a rollback, like the real app does when the request ends
    dbSession.rollback()
    assert countComplaintsFor(dbSession, "CUS900") == 2
