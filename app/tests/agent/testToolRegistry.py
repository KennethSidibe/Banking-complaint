import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from agent.toolRegistry import TOOL_REGISTRY, ToolDefinition, ToolRegistry
from agent.tools import LookupTools
from schemas.toolSchemas import ComplaintIdInput, CustomerFacts

# The registry on its own: no database, no model.

TOOL_SCHEMAS_FILE = Path(__file__).parents[3] / "specs" / "agent" / "tool_schemas.json"


def makeTool(name):
    return ToolDefinition(name=name, description="test tool", inputModel=ComplaintIdInput, outputModel=CustomerFacts)


# ===== THE REAL REGISTRY =====

def testEveryRegisteredToolHasAMethod():
    for name in TOOL_REGISTRY.names():
        assert callable(getattr(LookupTools, name, None)), f"LookupTools has no method {name}"


def testEveryToolMethodIsRegistered():
    # a method that isn't registered can never be called by the agent, so it was probably forgotten
    methods = [name for name in vars(LookupTools) if not name.startswith("_") and name != "callTool"]

    assert sorted(methods) == sorted(TOOL_REGISTRY.names())


def testToolsAreInCatalogueOrder():
    assert TOOL_REGISTRY.names() == ["getComplaint", "getCustomer", "getAccount", "getServiceRequests",
                                     "getTransactions", "getFees", "getComplaintStatusHistory",
                                     "getPolicyDocument", "getPolicySection", "searchPolicies"]


def testEveryToolOnlyReadsToday():
    assert TOOL_REGISTRY.readOnlyTools() == TOOL_REGISTRY.all()


def testJsonFileIsUpToDate():
    # fails when a tool or a schema changed and the file wasn't regenerated:
    # run from app/:  ../.venv/bin/python -m agent.toolRegistry
    assert json.loads(TOOL_SCHEMAS_FILE.read_text()) == TOOL_REGISTRY.toJson()


# ===== THE CLASSES =====

def testDuplicateNameIsRefused():
    registry = ToolRegistry([makeTool("getThing")])

    with pytest.raises(ValueError):
        registry.add(makeTool("getThing"))


def testGetUnknownToolGivesNone():
    registry = ToolRegistry([makeTool("getThing")])

    assert registry.get("deleteThing") is None
    assert not registry.has("deleteThing")
    assert registry.has("getThing")


def testValidateInputChecksTheArguments():
    tool = makeTool("getThing")

    assert tool.validateInput({"complaintId": "CMP001"}).complaintId == "CMP001"
    with pytest.raises(ValidationError):
        tool.validateInput({})


def testToolDefinitionCantBeChanged():
    tool = makeTool("getThing")

    with pytest.raises(AttributeError):
        tool.name = "somethingElse"
