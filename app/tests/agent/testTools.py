from datetime import date, datetime
from decimal import Decimal

import pytest
from sqlalchemy.exc import OperationalError

from dependencies import buildLookupTools
from models.Enums import AccountStatus, AccountType, ComplaintCategory, ComplaintChannel, ComplaintStatus
from models.models import Account, Complaint, Fee, PolicyDocument, PolicySection, ServiceRequest, Transaction
from RAG.bm25 import PyBM25Retriever
from RAG.config import CONFIG
from RAG.crossEncoder import PyCrossEncoderReranker
from RAG.policyChunker import PyDocxChunker, load_or_build_chunks
from schemas.toolSchemas import ToolError
from tests.fakeData import endTestTransaction, startTestTransaction

# Each tool on its own, without the agent (Exercise 5.2.1).
# Real repositories on MySQL with the fake data from tests/fakeData.py, plus the rows below, all rolled back.
# CMP990 is linked to account ACC900, CMP900 (from fakeData) has no account.

COMPLAINT_TOOLS = ["getComplaint", "getCustomer", "getAccount", "getServiceRequests", "getTransactions",
                   "getFees", "getComplaintStatusHistory"]


def addToolData(session):
    session.add(Account(accountId="ACC900", customerId="CUS900", accountType=AccountType.CHEQUING,
                        accountNumber="1234567890", status=AccountStatus.ACTIVE,
                        currentBalance=Decimal("100.00"), openedDate=date(2025, 6, 1)))
    session.add(PolicyDocument(policyId="POL900", policyName="Test Fee Policy", versionNumber="1.0",
                               effectiveDate=date(2026, 1, 1), status="ACTIVE"))
    session.flush()
    session.add(Complaint(complaintId="CMP990", customerId="CUS900", accountId="ACC900",
                          channel=ComplaintChannel.WEB, category=ComplaintCategory.FEE_DISPUTE,
                          complaintText="Overdraft fee charged", status=ComplaintStatus.OPEN,
                          assignedAnalystId="EMP900"))
    session.add(ServiceRequest(requestId="SRQ900", customerId="CUS900", accountId="ACC900", requestType="PIN Reset",
                               status="CLOSED", createdAt=datetime(2026, 1, 1), closedAt=datetime(2026, 1, 2)))
    session.add(ServiceRequest(requestId="SRQ901", customerId="CUS900", accountId="ACC900",
                               requestType="Card Replacement", status="OPEN", createdAt=datetime(2026, 3, 1)))
    session.add(Transaction(transactionId="TXN900", accountId="ACC900", transactionType="DEBIT",
                            amount=Decimal("80.00"), processedAt=datetime(2026, 2, 10, 9, 0)))
    session.add(Transaction(transactionId="TXN901", accountId="ACC900", transactionType="DEBIT",
                            amount=Decimal("45.00"), processedAt=datetime(2026, 2, 11, 23, 30)))
    session.add(Transaction(transactionId="TXN902", accountId="ACC900", transactionType="CREDIT",
                            amount=Decimal("500.00"), processedAt=datetime(2026, 3, 1, 12, 0)))
    session.add(PolicySection(sectionId="SEC900", policyId="POL900", sectionTitle="Overdraft",
                              sectionText="Overdraft fees can be reversed once a year."))
    session.flush()
    session.add(Fee(feeId="FEE900", accountId="ACC900", transactionId="TXN901", feeType="Overdraft",
                    amount=Decimal("45.00"), chargedAt=datetime(2026, 2, 11, 23, 31), reversedFlag=False))
    # only ends a savepoint, the test transaction still rolls it back
    session.commit()


@pytest.fixture
def dbSession():
    connection, outerTransaction, session = startTestTransaction()
    addToolData(session)
    yield session
    endTestTransaction(connection, outerTransaction, session)


@pytest.fixture
def tools(dbSession):
    return buildLookupTools(dbSession)


# ===== NORMAL =====

def testGetComplaint(tools):
    complaint = tools.callTool("getComplaint", {"complaintId": "CMP990"})

    assert complaint.complaintId == "CMP990"
    assert complaint.category == ComplaintCategory.FEE_DISPUTE


def testGetCustomerLeavesOutContactDetails(tools):
    customer = tools.callTool("getCustomer", {"complaintId": "CMP990"})

    assert customer.customerId == "CUS900"
    assert "email" not in customer.model_dump()
    assert "phoneNumber" not in customer.model_dump()


def testGetAccountMasksTheAccountNumber(tools):
    account = tools.callTool("getAccount", {"complaintId": "CMP990"})

    assert account.accountId == "ACC900"
    assert account.accountNumberLastFour == "7890"
    assert "1234567890" not in account.model_dump_json()


def testGetServiceRequestsNewestFirst(tools):
    output = tools.callTool("getServiceRequests", {"complaintId": "CMP990"})

    assert [request.requestId for request in output.serviceRequests] == ["SRQ901", "SRQ900"]


def testGetTransactionsOldestFirst(tools):
    output = tools.callTool("getTransactions", {"complaintId": "CMP990"})

    assert [transaction.transactionId for transaction in output.transactions] == ["TXN900", "TXN901", "TXN902"]


def testGetFees(tools):
    output = tools.callTool("getFees", {"complaintId": "CMP990"})

    assert len(output.fees) == 1
    assert output.fees[0].transactionId == "TXN901"
    assert output.fees[0].reversed is False


def testGetPolicyDocumentAndSection(tools):
    policy = tools.callTool("getPolicyDocument", {"policyId": "POL900"})
    section = tools.callTool("getPolicySection", {"sectionId": "SEC900"})

    assert policy.policyName == "Test Fee Policy"
    assert section.policyId == "POL900"
    assert "reversed once a year" in section.sectionText


def testToolsNeverWrite(tools, dbSession):
    for name in COMPLAINT_TOOLS:
        tools.callTool(name, {"complaintId": "CMP990"})
    tools.callTool("getPolicyDocument", {"policyId": "POL900"})
    tools.callTool("getPolicySection", {"sectionId": "SEC900"})

    assert not dbSession.new
    assert not dbSession.dirty
    assert not dbSession.deleted


# ===== BOUNDARY =====

def testTransactionDatesIncludeTheWholeLastDay(tools):
    # TXN901 is at 23:30 on the 11th, toDate on the 11th still includes it
    output = tools.callTool("getTransactions", {"complaintId": "CMP990", "fromDate": "2026-02-11",
                                                "toDate": "2026-02-11"})

    assert [transaction.transactionId for transaction in output.transactions] == ["TXN901"]


def testTransactionDatesInTheWrongOrder(tools):
    result = tools.callTool("getTransactions", {"complaintId": "CMP990", "fromDate": "2026-03-01",
                                                "toDate": "2026-02-01"})

    assert isinstance(result, ToolError)
    assert result.code == "VALIDATION_ERROR"
    assert result.nextStep == "Fix the arguments and call the tool again."


def testComplaintWithNoHistoryGivesAnEmptyList(tools):
    output = tools.callTool("getComplaintStatusHistory", {"complaintId": "CMP990"})

    assert output.history == []


@pytest.mark.parametrize("name", ["getAccount", "getTransactions", "getFees"])
def testComplaintWithoutAccount(tools, name):
    result = tools.callTool(name, {"complaintId": "CMP900"})

    assert isinstance(result, ToolError)
    assert result.code == "NO_ACCOUNT_LINKED"


# ===== FAILURE =====

@pytest.mark.parametrize("name", COMPLAINT_TOOLS)
def testUnknownComplaint(tools, name):
    result = tools.callTool(name, {"complaintId": "CMP999999"})

    assert isinstance(result, ToolError)
    assert result.code == "COMPLAINT_NOT_FOUND"
    assert result.nextStep


def testAccountMissingFromTheDatabase(tools):
    # the foreign key prevents it, so the repository is told to find nothing
    tools.toolService.accountService.accountRepository.getById = lambda accountId: None

    result = tools.callTool("getAccount", {"complaintId": "CMP990"})

    assert result.code == "ACCOUNT_NOT_FOUND"
    assert "ACC900" in result.message


def testUnknownPolicyAndSection(tools):
    assert tools.callTool("getPolicyDocument", {"policyId": "POL999999"}).code == "POLICY_NOT_FOUND"
    assert tools.callTool("getPolicySection", {"sectionId": "SEC999999"}).code == "POLICY_SECTION_NOT_FOUND"


@pytest.mark.parametrize("name, arguments", [
    ("getComplaint", {}),
    ("getComplaint", {"complaintId": 42}),
    ("getTransactions", {"complaintId": "CMP990", "fromDate": "not a date"}),
    ("searchPolicies", {"question": ""}),
    ("searchPolicies", {"question": "fees", "maxResults": 9}),
])
def testInvalidArguments(tools, name, arguments):
    result = tools.callTool(name, arguments)

    assert isinstance(result, ToolError)
    assert result.code == "INVALID_INPUT"


def testUnknownTool(tools):
    result = tools.callTool("deleteComplaint", {"complaintId": "CMP990"})

    assert result.code == "UNKNOWN_TOOL"


def testDatabaseDown(tools):
    def databaseDown(complaintId):
        raise OperationalError("SELECT", {}, Exception("connection refused"))
    tools.toolService.complaintService.complaintRepository.getComplaintById = databaseDown

    result = tools.callTool("getComplaint", {"complaintId": "CMP990"})

    assert result.code == "DEPENDENCY_UNAVAILABLE"


def testUnexpectedErrorBecomesAToolError(tools):
    def broken(complaintId):
        raise RuntimeError("something odd")
    tools.toolService.complaintService.complaintRepository.getComplaintById = broken

    result = tools.callTool("getComplaint", {"complaintId": "CMP990"})

    assert result.code == "TOOL_FAILED"
    assert "something odd" not in result.message


# ===== POLICY SEARCH, without OpenAI =====
# The real BM25 and cross-encoder stand in for the whole funnel (the bi-encoder needs OpenAI, it is
# tested with the real funnel in tests/rag/testSearchPoliciesTool.py). searchPolicies doesn't use the database.

@pytest.fixture(scope="module")
def searchTools():
    chunks = load_or_build_chunks(PyDocxChunker(CONFIG))
    funnel = (PyBM25Retriever(chunks, CONFIG), [PyCrossEncoderReranker(CONFIG)])
    return buildLookupTools(None, policyFunnel=funnel)


def testSearchPoliciesReturnsNumberedPolicyText(searchTools):
    output = searchTools.callTool("searchPolicies", {"question": "Who must approve a compensation payment "
                                                                 "of CAD 1,000.01?", "maxResults": 3})

    assert [chunk.number for chunk in output.chunks] == [1, 2, 3]
    scores = [chunk.score for chunk in output.chunks]
    assert scores == sorted(scores, reverse=True)
    for chunk in output.chunks:
        assert chunk.sourceId and chunk.text and chunk.chunkId
    assert "BUL-2026-01" in [chunk.sourceId for chunk in output.chunks]
