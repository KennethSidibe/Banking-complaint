import json
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session

from app import app
from dependencies import getSession, getCustomerService
from loggingConfig import JsonFormatter
from tests.fakeData import startTestTransaction, endTestTransaction

# Failure matrix (exercise 3.3.2 step 4): missing, invalid, db unavailable, unexpected error
# Real services and repositories on MySQL with fake data, every change is rolled back

# a service that crashes in a way nobody planned for
class BrokenCustomerService:

    def getCustomer(self, customerId):
        raise RuntimeError("boom, secret complaint narrative inside the error")

# port 1 has nothing listening, so the first query fails like a database that is down
brokenEngine = create_engine(URL.create("mysql+pymysql", username="nobody", host="127.0.0.1", port=1, database="none"))

def getBrokenSession():
    with Session(brokenEngine) as session:
        yield session

class TestErrors(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)
        self.connection, self.outerTransaction, self.session = startTestTransaction()

        # every request uses the test session instead of opening a real one
        def getTestSession():
            yield self.session

        app.dependency_overrides[getSession] = getTestSession

    def tearDown(self):
        # or one test's broken service leaks into the next one
        app.dependency_overrides = {}
        endTestTransaction(self.connection, self.outerTransaction, self.session)

    # every error response has the same shape and the same id in the body and the header
    def assertErrorShape(self, response, statusCode, code):
        body = response.json()
        self.assertEqual(response.status_code, statusCode)
        self.assertEqual(body["code"], code)
        self.assertTrue(body["message"])
        self.assertEqual(body["correlation_id"], response.headers["X-Correlation-ID"])
        self.assertNotIn("Traceback", response.text)

    # missing

    def testMissingCustomer(self):
        response = self.client.get("/customers/NOPE")
        self.assertErrorShape(response, 404, "CUSTOMER_NOT_FOUND")

    def testMissingCustomerOnEmailUpdate(self):
        response = self.client.patch("/customers/NOPE/email", json={"email": "new@email.com"})
        self.assertErrorShape(response, 404, "CUSTOMER_NOT_FOUND")

    def testMissingEmployee(self):
        response = self.client.patch("/employees/NOPE/email", json={"email": "new@email.com"})
        self.assertErrorShape(response, 404, "EMPLOYEE_NOT_FOUND")

    def testMissingComplaintOnStatusChange(self):
        response = self.client.post("/complaintStatusHistory/",
                                    json={"complaintId": "NOPE", "newStatus": "IN_PROGRESS", "changedBy": "EMP900"})
        self.assertErrorShape(response, 404, "COMPLAINT_NOT_FOUND")

    def testUnknownUrl(self):
        response = self.client.get("/nothingHere")
        self.assertErrorShape(response, 404, "NOT_FOUND")

    # invalid

    def testInvalidStatusTransition(self):
        # CMP903 is CLOSED in the fake data, a closed complaint cannot reopen
        response = self.client.post("/complaintStatusHistory/",
                                    json={"complaintId": "CMP903", "newStatus": "OPEN", "changedBy": "EMP900"})
        self.assertErrorShape(response, 409, "INVALID_STATUS_TRANSITION")

    def testComplaintForUnknownCustomer(self):
        response = self.client.post("/complaints/", json={"customerId": "NOPE", "channel": "Email",
                                                          "category": "Fee Dispute", "complaintText": "Charged twice",
                                                          "assignedAnalystId": "EMP900"})
        self.assertErrorShape(response, 404, "CUSTOMER_NOT_FOUND")

    def testEmptyComplaintText(self):
        response = self.client.post("/complaints/", json={"customerId": "CUS900", "channel": "Email",
                                                          "category": "Fee Dispute", "complaintText": "   ",
                                                          "assignedAnalystId": "EMP900"})
        self.assertErrorShape(response, 422, "VALIDATION_ERROR")

    def testMissingBodyFields(self):
        response = self.client.post("/customers/", json={})
        self.assertErrorShape(response, 422, "VALIDATION_ERROR")

    def testValidationErrorDoesNotEchoNarrative(self):
        # customerId is missing, so pydantic rejects it. Its default 422 would send the whole input back
        narrative = "my card was charged twice and nobody answers"
        with self.assertLogs("complaintApi", level="INFO") as logs:
            response = self.client.post("/complaints/", json={"channel": "Email", "category": "Fee Dispute",
                                                              "complaintText": narrative, "assignedAnalystId": "EMP900"})

        self.assertErrorShape(response, 422, "VALIDATION_ERROR")
        self.assertNotIn(narrative, response.text)
        for record in logs.records:
            self.assertNotIn(narrative, JsonFormatter().format(record))

    # db unavailable

    def testDatabaseUnavailable(self):
        app.dependency_overrides = {getSession: getBrokenSession}
        response = self.client.get("/employees/")
        self.assertErrorShape(response, 503, "DEPENDENCY_UNAVAILABLE")

    # unexpected error

    def testUnexpectedError(self):
        app.dependency_overrides[getCustomerService] = lambda: BrokenCustomerService()
        with self.assertLogs("complaintApi", level="INFO") as logs:
            response = self.client.get("/customers/CUS001")

        self.assertErrorShape(response, 500, "INTERNAL_ERROR")
        # the exception message never leaves the app, in the response or the log
        self.assertNotIn("boom", response.text)
        logLine = json.loads(JsonFormatter().format(logs.records[-1]))
        self.assertNotIn("boom", json.dumps(logLine))
        self.assertEqual(logLine["error_type"], "RuntimeError")

    # correlation id + log line

    def testCorrelationIdIsPropagated(self):
        response = self.client.get("/customers/NOPE", headers={"X-Correlation-ID": "test-123"})

        self.assertEqual(response.headers["X-Correlation-ID"], "test-123")
        self.assertEqual(response.json()["correlation_id"], "test-123")

    def testCorrelationIdIsGeneratedWhenTooLong(self):
        response = self.client.get("/customers/NOPE", headers={"X-Correlation-ID": "x" * 500})
        self.assertNotEqual(response.headers["X-Correlation-ID"], "x" * 500)

    def testSuccessHasCorrelationIdToo(self):
        response = self.client.get("/customers/CUS900")
        self.assertEqual(response.status_code, 200)
        self.assertIn("X-Correlation-ID", response.headers)

    def testLogLineHasRequiredFields(self):
        with self.assertLogs("complaintApi", level="INFO") as logs:
            response = self.client.get("/customers/NOPE")

        logLine = json.loads(JsonFormatter().format(logs.records[-1]))
        # required by specs/logging_requirements.md
        for field in ["timestamp", "level", "correlation_id", "operation", "outcome", "duration_ms"]:
            self.assertIn(field, logLine)
        self.assertEqual(logLine["correlation_id"], response.json()["correlation_id"])
        self.assertEqual(logLine["operation"], "GET /customers/{customerId}")
        self.assertEqual(logLine["outcome"], "client_error")
        self.assertEqual(logLine["error_code"], "CUSTOMER_NOT_FOUND")

if __name__ == "__main__":
    unittest.main()
