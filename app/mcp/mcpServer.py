# A small MCP server: it lets an MCP client (Claude Code, Claude Desktop, the MCP Inspector...)
# use the agent's lookup tools (agent/tools.py), the same tools the investigation agent uses.
#
# MCP is JSON-RPC: the client sends {"jsonrpc": "2.0", "id": 1, "method": "...", "params": {...}}
# and we answer {"jsonrpc": "2.0", "id": 1, "result": {...}} (or "error" instead of "result").
# Only 3 methods matter here:
#   initialize  -> who we are and what we can do (tools only)
#   tools/list  -> the tools, with the JSON schema of their arguments
#   tools/call  -> run one tool
# A message without an id is a notification (e.g. notifications/initialized): no answer.
#
# No MCP package: the protocol is small enough to write by hand, and this file shows all of it.
# The route is api/mcpRoutes.py (POST /mcp), how to use it is in documentation/MCP_CHEATSHEET.md.

from agent.toolRegistry import TOOL_REGISTRY
from agent.tools import LookupTools
from schemas.toolSchemas import ToolError

SERVER_NAME = "banking-complaints"
SERVER_VERSION = "1.0.0"

# the MCP versions we understand, newest first. If the client asks for one of them we answer with it,
# otherwise we answer with the newest and the client decides if it can work with it
PROTOCOL_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26"]

# JSON-RPC error codes (from the JSON-RPC spec)
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602


def handleMessage(message, tools:LookupTools):
    # returns the answer to send back, or None for a notification
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or "method" not in message:
        return errorAnswer(None, INVALID_REQUEST, "Not a JSON-RPC 2.0 message.")

    if "id" not in message:
        return None

    messageId = message["id"]
    method = message["method"]
    params = message.get("params") or {}

    if method == "initialize":
        return answer(messageId, initialize(params))
    if method == "ping":
        return answer(messageId, {})
    if method == "tools/list":
        return answer(messageId, listTools())
    if method == "tools/call":
        if "name" not in params:
            return errorAnswer(messageId, INVALID_PARAMS, "tools/call needs a tool name.")
        return answer(messageId, callTool(tools, params["name"], params.get("arguments") or {}))

    return errorAnswer(messageId, METHOD_NOT_FOUND, f"Unknown method {method}.")


def initialize(params):
    askedVersion = params.get("protocolVersion")
    if askedVersion in PROTOCOL_VERSIONS:
        version = askedVersion
    else:
        version = PROTOCOL_VERSIONS[0]

    return {
        "protocolVersion": version,
        # we only have tools, and the list never changes while the app runs
        "capabilities": {"tools": {"listChanged": False}},
        "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        "instructions": "Read-only lookups on bank complaints: start with getComplaint, "
                        "then use the complaint id with the other tools.",
    }


def listTools():
    toolList = []
    for tool in TOOL_REGISTRY.all():
        toolList.append({
            "name": tool.name,
            "description": tool.description,
            # the same Pydantic model that checks the arguments, as JSON schema
            "inputSchema": tool.inputModel.model_json_schema(),
            "annotations": {"readOnlyHint": tool.readOnly},
        })
    return {"tools": toolList}


def callTool(tools:LookupTools, name:str, arguments:dict):
    # callTool never raises: a problem (unknown tool, bad arguments, unknown complaint...) comes back as a ToolError
    result = tools.callTool(name, arguments)

    # MCP wants the result as a list of content blocks, here one block of JSON text.
    # isError tells the client (and the model) that the tool failed, the text says why and what to do next
    return {
        "content": [{"type": "text", "text": result.model_dump_json()}],
        "isError": isinstance(result, ToolError),
    }


def answer(messageId, result):
    return {"jsonrpc": "2.0", "id": messageId, "result": result}


def errorAnswer(messageId, code, message):
    return {"jsonrpc": "2.0", "id": messageId, "error": {"code": code, "message": message}}
