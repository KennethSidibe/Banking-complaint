import json

import pytest
from fastapi.testclient import TestClient

from app import app
from dependencies import buildLookupTools, getMcpTools
from tests.fakeData import endTestTransaction, startTestTransaction

# The MCP server (mcp/mcpServer.py) through its routes (api/mcpRoutes.py), like a real MCP client would use it.
# The real tools on MySQL with the fake data from tests/fakeData.py (CMP900, CUS900), rolled back.
# searchPolicies is not called here: it loads the RAG models and calls OpenAI.


@pytest.fixture
def dbSession():
    connection, outerTransaction, session = startTestTransaction()
    yield session
    endTestTransaction(connection, outerTransaction, session)


@pytest.fixture
def client(dbSession):
    # the app's normal account with the fake data, instead of the agent's account on the course data
    app.dependency_overrides[getMcpTools] = lambda: buildLookupTools(dbSession)
    yield TestClient(app)
    app.dependency_overrides.clear()


def sendMessage(client, method, params=None, messageId=1):
    message = {"jsonrpc": "2.0", "id": messageId, "method": method}
    if params is not None:
        message["params"] = params
    return client.post("/mcp", json=message)


# ===== THE MCP ENDPOINT =====

def testInitializeSaysWhoWeAre(client):
    response = sendMessage(client, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                                  "clientInfo": {"name": "test", "version": "1"}})

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 1
    assert body["result"]["protocolVersion"] == "2025-06-18"
    assert body["result"]["serverInfo"]["name"] == "banking-complaints"
    assert "tools" in body["result"]["capabilities"]


def testInitializeWithAnUnknownVersionAnswersWithOurNewest(client):
    response = sendMessage(client, "initialize", {"protocolVersion": "1999-01-01"})

    assert response.json()["result"]["protocolVersion"] == "2025-11-25"


def testNotificationGetsNoAnswer(client):
    response = client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"})

    assert response.status_code == 202
    assert response.content == b""


def testPing(client):
    assert sendMessage(client, "ping").json()["result"] == {}


def testToolsListHasEveryToolWithItsSchema(client):
    tools = sendMessage(client, "tools/list").json()["result"]["tools"]

    names = [tool["name"] for tool in tools]
    assert len(tools) == 10
    assert "getComplaint" in names
    assert "searchPolicies" in names
    getComplaint = tools[names.index("getComplaint")]
    assert getComplaint["inputSchema"]["required"] == ["complaintId"]
    assert getComplaint["annotations"]["readOnlyHint"] is True


def testToolsCallReturnsTheComplaint(client):
    response = sendMessage(client, "tools/call", {"name": "getComplaint", "arguments": {"complaintId": "CMP900"}})

    result = response.json()["result"]
    assert result["isError"] is False
    complaint = json.loads(result["content"][0]["text"])
    assert complaint["complaintId"] == "CMP900"
    assert complaint["complaintText"] == "Charged twice"


def testToolsCallNeverSendsContactDetails(client):
    response = sendMessage(client, "tools/call", {"name": "getCustomer", "arguments": {"complaintId": "CMP900"}})

    text = response.json()["result"]["content"][0]["text"]
    assert "CUS900" in text
    assert "old@email.com" not in text


def testUnknownComplaintIsAToolError(client):
    response = sendMessage(client, "tools/call", {"name": "getComplaint", "arguments": {"complaintId": "CMP999999"}})

    result = response.json()["result"]
    assert result["isError"] is True
    assert json.loads(result["content"][0]["text"])["code"] == "COMPLAINT_NOT_FOUND"


def testMissingArgumentIsAToolError(client):
    response = sendMessage(client, "tools/call", {"name": "getComplaint", "arguments": {}})

    result = response.json()["result"]
    assert result["isError"] is True
    assert json.loads(result["content"][0]["text"])["code"] == "INVALID_INPUT"


def testUnknownToolIsAToolError(client):
    response = sendMessage(client, "tools/call", {"name": "deleteComplaint", "arguments": {"complaintId": "CMP900"}})

    result = response.json()["result"]
    assert result["isError"] is True
    assert json.loads(result["content"][0]["text"])["code"] == "UNKNOWN_TOOL"


def testToolsCallWithoutANameIsInvalidParams(client):
    response = sendMessage(client, "tools/call", {"arguments": {}})

    assert response.json()["error"]["code"] == -32602


def testUnknownMethodIsMethodNotFound(client):
    response = sendMessage(client, "resources/list")

    assert response.json()["error"]["code"] == -32601


def testNotJsonIsAParseError(client):
    response = client.post("/mcp", content="not json", headers={"Content-Type": "application/json"})

    assert response.json()["error"]["code"] == -32700


def testNotJsonRpcIsAnInvalidRequest(client):
    response = client.post("/mcp", json={"method": "tools/list", "id": 1})

    assert response.json()["error"]["code"] == -32600


def testGetOnTheEndpointIs405(client):
    # the MCP spec: 405 means "this server doesn't stream messages to the client"
    assert client.get("/mcp").status_code == 405


# ===== THE /docs SHORTCUTS =====

def testListToolsShortcut(client):
    response = client.get("/mcp/tools")

    assert response.status_code == 200
    assert len(response.json()["tools"]) == 10


def testCallToolShortcut(client):
    response = client.post("/mcp/tools/getComplaintStatusHistory", json={"complaintId": "CMP900"})

    assert response.status_code == 200
    assert response.json()["isError"] is False
