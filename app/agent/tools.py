# The agent's lookup tools (Exercise 5.2.1), one method per tool in specs/agent/tool_catalogue.md.
# Inputs and outputs are the schemas in schemas/toolSchemas.py.
# Every tool only reads, nothing is ever saved.
# The agent calls callTool(name, arguments): it checks the arguments,
# runs the tool and turns any problem
# into a ToolError with a next step, so a tool never crashes the agent.
#
# The tools only talk to ToolService (services/toolService.py): no session, no repository here.
# tests/agent/testToolBoundaries.py fails if someone imports one.

from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from agent.toolRegistry import TOOL_REGISTRY, ToolRegistry
from errors import AppError
from schemas.complaintSchemas import ComplaintResponse
from schemas.complaintStatusHistorySchemas import ComplaintStatusHistoryResponse
from schemas.toolSchemas import (AccountFacts, ComplaintIdInput,
                                 CustomerFacts, FeeFacts, FeesOutput,
                                 PolicyChunk, PolicyDocumentFacts, PolicyDocumentInput,
                                 PolicySearchOutput,
                                 PolicySectionFacts, PolicySectionInput, SearchPoliciesInput,
                                 ServiceRequestFacts,
                                 ServiceRequestsOutput, StatusHistoryOutput, ToolError,
                                 TransactionFacts,
                                 TransactionsInput, TransactionsOutput)
from services.toolService import ToolService

# what the agent should do after each error, the same list as tool_error_matrix.csv
NEXT_STEPS = {
    "COMPLAINT_NOT_FOUND": "Stop and tell the analyst the complaint id is unknown.",
    "CUSTOMER_NOT_FOUND": "Stop and tell the analyst the complaint's customer is missing.",
    "NO_ACCOUNT_LINKED": "Continue without account, transaction and fee facts.",
    "ACCOUNT_NOT_FOUND": "Stop and tell the analyst the complaint's account is missing.",
    "POLICY_NOT_FOUND": "Continue without this policy, or use searchPolicies.",
    "POLICY_SECTION_NOT_FOUND": "Continue without this section, or use searchPolicies.",
    "INVALID_INPUT": "Fix the arguments and call the tool again.",
    "VALIDATION_ERROR": "Fix the arguments and call the tool again.",
    "UNKNOWN_TOOL": "Use one of the tools in the tool catalogue.",
    "NOT_ALLOWED": "Only use the complaint id you were given.",
    "DEPENDENCY_UNAVAILABLE": "Stop and tell the analyst the system is unavailable.",
    "TOOL_FAILED": "Stop and tell the analyst the tool failed.",
}

def toolError(code, message):
    # an error code missing from NEXT_STEPS gets the safest next step instead of crashing here
    return ToolError(code=code, message=message, nextStep=NEXT_STEPS.get(code, NEXT_STEPS["TOOL_FAILED"]))


class LookupTools:
    def __init__(self, toolService:ToolService, registry:ToolRegistry = TOOL_REGISTRY):
        self.toolService = toolService
        # the tools the agent may call: a name that isn't registered is refused, even if a method has that name
        self.registry = registry

    def callTool(self, name:str, arguments:dict):
        tool = self.registry.get(name)
        if tool is None:
            return toolError("UNKNOWN_TOOL", f"There is no tool called {name}.")
        try:
            toolInput = tool.validateInput(arguments)
        except ValidationError as e:
            # only the field names, the values could hold personal data
            fields = ", ".join(str(error["loc"][0]) for error in e.errors() if error["loc"])
            return toolError("INVALID_INPUT", f"Missing or invalid: {fields}.")
        try:
            return getattr(self, name)(toolInput)
        except AppError as e:
            return toolError(e.code, str(e))
        except OperationalError:
            return toolError("DEPENDENCY_UNAVAILABLE", "The database can't be reached.")
        except Exception as e:
            # only the error type, the message could hold the question or an API key
            return toolError("TOOL_FAILED", f"{name} failed with {type(e).__name__}.")

    # ===== COMPLAINT TOOLS =====

    def getComplaint(self, toolInput:ComplaintIdInput):
        complaint = self.toolService.getComplaint(toolInput.complaintId)
        return ComplaintResponse.model_validate(complaint)

    def getCustomer(self, toolInput:ComplaintIdInput):
        customer = self.toolService.getCustomer(toolInput.complaintId)
        # no email and no phone number (FR-015)
        return CustomerFacts(customerId=customer.customerId,
                             firstName=customer.firstName,
                             lastName=customer.lastName,
                             segment=customer.segment,
                             customerSince=customer.dateCreated)

    def getAccount(self, toolInput:ComplaintIdInput):
        account = self.toolService.getAccount(toolInput.complaintId)
        return AccountFacts(accountId=account.accountId,
                            accountType=account.accountType,
                            status=account.status,
                            accountNumberLastFour=account.accountNumber[-4:],
                            currentBalance=account.currentBalance,
                            openedDate=account.openedDate)

    def getServiceRequests(self, toolInput:ComplaintIdInput):
        serviceRequests = self.toolService.getServiceRequests(toolInput.complaintId)
        return ServiceRequestsOutput(serviceRequests=[ServiceRequestFacts.model_validate(request)
                                                      for request in serviceRequests])

    def getTransactions(self, toolInput:TransactionsInput):
        transactions = self.toolService.getTransactions(toolInput.complaintId, toolInput.fromDate, toolInput.toDate)
        return TransactionsOutput(transactions=[TransactionFacts.model_validate(transaction)
                                                for transaction in transactions])

    def getFees(self, toolInput:ComplaintIdInput):
        fees = self.toolService.getFees(toolInput.complaintId)
        return FeesOutput(fees=[FeeFacts(feeId=fee.feeId, accountId=fee.accountId, transactionId=fee.transactionId,
                                         feeType=fee.feeType, amount=fee.amount, chargedAt=fee.chargedAt,
                                         reversed=bool(fee.reversedFlag))
                                for fee in fees])

    def getComplaintStatusHistory(self, toolInput:ComplaintIdInput):
        history = self.toolService.getStatusHistory(toolInput.complaintId)
        return StatusHistoryOutput(history=[ComplaintStatusHistoryResponse.model_validate(row) for row in history])

    # ===== POLICY TOOLS =====

    def getPolicyDocument(self, toolInput:PolicyDocumentInput):
        policy = self.toolService.getPolicyDocument(toolInput.policyId)
        return PolicyDocumentFacts.model_validate(policy)

    def getPolicySection(self, toolInput:PolicySectionInput):
        section = self.toolService.getPolicySection(toolInput.sectionId)
        return PolicySectionFacts.model_validate(section)

    def searchPolicies(self, toolInput:SearchPoliciesInput):
        selected = self.toolService.searchPolicies(toolInput.question, toolInput.maxResults)
        chunks = []
        for number, candidate in enumerate(selected, start=1):
            chunk = candidate.chunk
            chunks.append(PolicyChunk(number=number, chunkId=chunk.id, sourceId=chunk.source_id,
                                      title=chunk.title, text=chunk.text, score=candidate.score))
        return PolicySearchOutput(chunks=chunks)
