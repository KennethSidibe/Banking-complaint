# The list of tools the agent can call (specs/agent/tool_catalogue.md), and the class that holds it.
# Each tool has a name, a description for the LLM, and the Pydantic models of its input and output
# (schemas/toolSchemas.py). LookupTools (agent/tools.py) has one method per tool, with the same name.
# Writes specs/agent/tool_schemas.json, run from app/:  ../.venv/bin/python -m agent.toolRegistry
import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel

from schemas.complaintSchemas import ComplaintResponse
from schemas.toolSchemas import (AccountFacts, ComplaintIdInput, CustomerFacts, FeesOutput, PolicyDocumentFacts,
                                 PolicyDocumentInput, PolicySearchOutput, PolicySectionFacts, PolicySectionInput,
                                 RecommendationDraft, SearchPoliciesInput, ServiceRequestsOutput, StatusHistoryOutput,
                                 ToolError, TransactionsInput, TransactionsOutput)


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    inputModel: type[BaseModel]
    outputModel: type[BaseModel]
    # every tool reads today, a tool that changes something 
    # (e.g. asking for approval) will be False
    readOnly: bool = True

    def validateInput(self, arguments:dict):
        # raises pydantic's ValidationError when an argument is missing or 
        # has the wrong type
        return self.inputModel.model_validate(arguments)

    def toJson(self):
        return {
            "name": self.name,
            "description": self.description,
            "readOnly": self.readOnly,
            "input": self.inputModel.model_json_schema(),
            "output": self.outputModel.model_json_schema(),
        }


class ToolRegistry:
    def __init__(self, tools:list[ToolDefinition]):
        self.toolsByName = {}
        for tool in tools:
            self.add(tool)

    def add(self, tool:ToolDefinition):
        # two tools with the same name would make one of them unreachable
        if tool.name in self.toolsByName:
            raise ValueError(f"A tool called {tool.name} is already registered")
        self.toolsByName[tool.name] = tool

    def get(self, name:str):
        # None for an unknown name, the caller decides what to do
        return self.toolsByName.get(name)

    def has(self, name:str):
        return name in self.toolsByName

    def names(self):
        return list(self.toolsByName)

    def all(self):
        return list(self.toolsByName.values())

    def readOnlyTools(self):
        return [tool for tool in self.all() if tool.readOnly]

    def toJson(self):
        # everything a reviewer or an MCP client needs to know about the tools
        return {
            "tools": [tool.toJson() for tool in self.all()],
            "toolError": ToolError.model_json_schema(),
            "agentOutput": RecommendationDraft.model_json_schema(),
        }

    def writeJson(self, path:Path):
        path.write_text(json.dumps(self.toJson(), indent=2))


TOOL_REGISTRY = ToolRegistry([
    ToolDefinition(name="getComplaint",
                   description="The complaint: category, channel, text, priority, status.",
                   inputModel=ComplaintIdInput, outputModel=ComplaintResponse),
    ToolDefinition(name="getCustomer",
                   description="The customer who made the complaint, without contact details.",
                   inputModel=ComplaintIdInput, outputModel=CustomerFacts),
    ToolDefinition(name="getAccount",
                   description="The account the complaint is about, number masked. "
                               "Returns the error NO_ACCOUNT_LINKED when the complaint has no account.",
                   inputModel=ComplaintIdInput, outputModel=AccountFacts),
    ToolDefinition(name="getServiceRequests",
                   description="Service requests of the complaint's customer.",
                   inputModel=ComplaintIdInput, outputModel=ServiceRequestsOutput),
    ToolDefinition(name="getTransactions",
                   description="Transactions of the complaint's account.",
                   inputModel=TransactionsInput, outputModel=TransactionsOutput),
    ToolDefinition(name="getFees",
                   description="Fees charged on the complaint's account.",
                   inputModel=ComplaintIdInput, outputModel=FeesOutput),
    ToolDefinition(name="getComplaintStatusHistory",
                   description="Every status change of the complaint.",
                   inputModel=ComplaintIdInput, outputModel=StatusHistoryOutput),
    ToolDefinition(name="getPolicyDocument",
                   description="One policy's name, version and effective date.",
                   inputModel=PolicyDocumentInput, outputModel=PolicyDocumentFacts),
    ToolDefinition(name="getPolicySection",
                   description="The text of one policy section.",
                   inputModel=PolicySectionInput, outputModel=PolicySectionFacts),
    ToolDefinition(name="searchPolicies",
                   description="Search the approved policies (RAG retrieval, no generated answer).",
                   inputModel=SearchPoliciesInput, outputModel=PolicySearchOutput),
])


if __name__ == "__main__":
    outputPath = Path(__file__).parents[2] / "specs" / "agent" / "tool_schemas.json"
    TOOL_REGISTRY.writeJson(outputPath)
    print(f"wrote {len(TOOL_REGISTRY.all())} tools to {outputPath}")
