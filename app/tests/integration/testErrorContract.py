import pytest

# the error contract from 3.3.2: same shape every time, correlation id in the body and the header

errorFields = {"code", "message", "correlation_id"}

@pytest.mark.parametrize("method, url, body, statusCode, code", [
    ("GET", "/customers/NOPE", None, 404, "CUSTOMER_NOT_FOUND"),
    ("PATCH", "/employees/NOPE/email", {"email": "a@b.com"}, 404, "EMPLOYEE_NOT_FOUND"),
    ("POST", "/complaintStatusHistory/", {"complaintId": "NOPE", "newStatus": "IN_PROGRESS", "changedBy": "EMP900"}, 404, "COMPLAINT_NOT_FOUND"),
    ("POST", "/complaintStatusHistory/", {"complaintId": "CMP901", "newStatus": "OPEN", "changedBy": "EMP900"}, 409, "INVALID_STATUS_TRANSITION"),
    ("POST", "/customers/", {}, 422, "VALIDATION_ERROR"),
    ("GET", "/nothingHere", None, 404, "NOT_FOUND"),
])
def testEveryErrorHasTheSameShape(method, url, body, statusCode, code, client):
    response = client.request(method, url, json=body)

    assert response.status_code == statusCode
    assert set(response.json().keys()) == errorFields
    assert response.json()["code"] == code
    assert response.json()["correlation_id"] == response.headers["X-Correlation-ID"]
    assert "Traceback" not in response.text

def testCallerCorrelationIdIsSentBack(client):
    response = client.get("/customers/CUS900", headers={"X-Correlation-ID": "integration-test-1"})

    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "integration-test-1"

def testDatabaseDownIs503(clientWithDatabaseDown):
    response = clientWithDatabaseDown.get("/employees/")

    assert response.status_code == 503
    assert response.json()["code"] == "DEPENDENCY_UNAVAILABLE"
    assert "Traceback" not in response.text

def testDatabaseDownOnCreateIs503(clientWithDatabaseDown):
    response = clientWithDatabaseDown.post("/complaints/", json={"customerId": "CUS900", "channel": "Email",
                                                                 "category": "Fee Dispute", "complaintText": "Charged twice",
                                                                 "assignedAnalystId": "EMP900"})

    assert response.status_code == 503
    assert response.json()["code"] == "DEPENDENCY_UNAVAILABLE"
