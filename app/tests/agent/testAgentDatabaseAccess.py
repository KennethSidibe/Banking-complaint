import os

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from database.databaseManager import agentEngine
from dependencies import buildLookupTools
from schemas.toolSchemas import ToolError

# The agent's MySQL account (AGENT_DB_USER), with the grants in database/agentAccess.sql.
# These tests check what MySQL itself allows, so they read the real course data and write nothing.
# Skipped where the account doesn't exist (e.g. GitHub Actions).

pytestmark = pytest.mark.skipif(not os.getenv("AGENT_DB_USER"), reason="AGENT_DB_USER is not set")


@pytest.fixture
def agentConnection():
    with agentEngine.connect() as connection:
        yield connection
        connection.rollback()


# ===== WHAT THE AGENT CAN READ =====

@pytest.mark.parametrize("table", ["complaint", "complaint_status_history", "account", "service_request",
                                   "transactions", "fee", "policy_document", "policy_section"])
def testAgentCanReadToolTables(agentConnection, table):
    count = agentConnection.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()

    assert count is not None


def testAgentCanReadCustomerWithoutContactDetails(agentConnection):
    agentConnection.execute(text("SELECT customer_id, first_name, last_name, segment, date_created FROM customer"))


# ===== WHAT MYSQL REFUSES =====

@pytest.mark.parametrize("column", ["email", "phone_number"])
def testAgentCantReadCustomerContactDetails(agentConnection, column):
    with pytest.raises(DBAPIError):
        agentConnection.execute(text(f"SELECT {column} FROM customer"))


@pytest.mark.parametrize("table", ["audit_log", "employee", "investigation", "recommendation", "review_request",
                                   "review_decision", "customer_response"])
def testAgentCantReadOtherTables(agentConnection, table):
    with pytest.raises(DBAPIError):
        agentConnection.execute(text(f"SELECT COUNT(*) FROM {table}"))


@pytest.mark.parametrize("statement", [
    "UPDATE complaint SET status = 'CLOSED' WHERE complaint_id = 'CMP001'",
    "DELETE FROM fee WHERE fee_id = 'FEE001'",
    "INSERT INTO policy_section (section_id, policy_id) VALUES ('SEC999', 'POL001')",
])
def testAgentCantWrite(agentConnection, statement):
    with pytest.raises(DBAPIError):
        agentConnection.execute(text(statement))


# ===== THE TOOLS WORK WITH THESE RIGHTS =====

@pytest.mark.parametrize("name, arguments", [
    ("getComplaint", {"complaintId": "CMP001"}),
    ("getCustomer", {"complaintId": "CMP001"}),
    ("getAccount", {"complaintId": "CMP001"}),
    ("getServiceRequests", {"complaintId": "CMP001"}),
    ("getTransactions", {"complaintId": "CMP001"}),
    ("getFees", {"complaintId": "CMP001"}),
    ("getComplaintStatusHistory", {"complaintId": "CMP001"}),
    ("getPolicyDocument", {"policyId": "POL001"}),
    ("getPolicySection", {"sectionId": "SEC001"}),
])
def testToolsWorkWithTheAgentAccount(name, arguments):
    with Session(agentEngine) as session:
        result = buildLookupTools(session).callTool(name, arguments)

    assert not isinstance(result, ToolError), result
