import json

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from agent.tools import LookupTools
from dependencies import getMcpTools
from mcp import mcpServer

router = APIRouter(prefix="/mcp", tags=["mcp"])

# POST /mcp is the MCP endpoint (the "Streamable HTTP" transport): the client posts one JSON-RPC message,
# we answer with one JSON-RPC message, or 202 and no body for a notification.
# GET /mcp is not defined, so FastAPI answers 405: the MCP spec says that's how a server
# tells the client it doesn't stream messages to it.
#
# GET /mcp/tools and POST /mcp/tools/{toolName} are not MCP, they are shortcuts to try the same tools
# from /docs or curl without writing JSON-RPC.

@router.post("")
async def mcpEndpoint(request: Request, tools: LookupTools = Depends(getMcpTools)):
    # read by hand instead of a Pydantic body: a bad message must get a JSON-RPC error, not FastAPI's 422
    try:
        message = json.loads(await request.body())
    except ValueError:
        return JSONResponse(mcpServer.errorAnswer(None, -32700, "The body is not valid JSON."))

    reply = mcpServer.handleMessage(message, tools)
    if reply is None:
        return Response(status_code=202)
    return JSONResponse(reply)


@router.get("/tools")
def listMcpTools():
    return mcpServer.listTools()


# the body is the tool's arguments, e.g. {"complaintId": "CMP001"} for getComplaint
@router.post("/tools/{toolName}")
def callMcpTool(toolName: str, arguments: dict, tools: LookupTools = Depends(getMcpTools)):
    return mcpServer.callTool(tools, toolName, arguments)
