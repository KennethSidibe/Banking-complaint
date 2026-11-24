# Typed inputs and outputs of the tools in specs/agent/tool_catalogue.md (Exercise 5.1.2).
# Every tool only reads. The complaint tools take the complaint id and nothing else, so the agent can't
# ask for another customer's data: the tool finds the customer and account through the complaint.
# Which tool uses which model is in agent/toolRegistry.py, which also writes specs/agent/tool_schemas.json.
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from models.Enums import AccountStatus, AccountType, CustomerSegment
from schemas.complaintStatusHistorySchemas import ComplaintStatusHistoryResponse


# ===== INPUTS =====

class ComplaintIdInput(BaseModel):
    complaintId: str = Field(description="The complaint being investigated, e.g. CMP001. "
                                         "Only data linked to this complaint is returned.")

class TransactionsInput(ComplaintIdInput):
    fromDate: date | None = Field(None, description="First day to include. Leave empty for no lower limit.")
    toDate: date | None = Field(None, description="Last day to include. Leave empty for no upper limit.")

class PolicyDocumentInput(BaseModel):
    policyId: str = Field(description="Policy id from the policy_document table, e.g. POL002.")

class PolicySectionInput(BaseModel):
    sectionId: str = Field(description="Section id from the policy_section table, e.g. SEC002.")

class SearchPoliciesInput(BaseModel):
    question: str = Field(min_length=1, description="What to look for in the approved policies, in plain words.")
    maxResults: int = Field(5, ge=1, le=5, description="How many policy chunks to return, best first.")


# ===== Output: COMPLAINT FACTS =====
# getComplaint returns ComplaintResponse and getComplaintStatusHistory returns ComplaintStatusHistoryResponse,
# the same schemas the API uses.

class CustomerFacts(BaseModel):
    """Email and phone number are never returned (FR-015: personal data is masked for the agent)."""
    customerId: str
    firstName: str
    lastName: str
    segment: CustomerSegment | None
    customerSince: datetime | None

class AccountFacts(BaseModel):
    accountId: str
    accountType: AccountType
    status: AccountStatus
    accountNumberLastFour: str = Field(max_length=4, description="Only the last four digits (FR-015).")
    currentBalance: Decimal | None
    openedDate: date

class ServiceRequestFacts(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    requestId: str
    accountId: str | None
    requestType: str | None = Field(description="e.g. PIN Reset, Card Replacement, Address Change.")
    status: str | None = Field(description="OPEN or CLOSED.")
    createdAt: datetime | None
    closedAt: datetime | None

class ServiceRequestsOutput(BaseModel):
    serviceRequests: list[ServiceRequestFacts] = Field(description="The service requests of the complaint's "
                                                                   "customer, newest first. Empty if none.")

class TransactionFacts(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    transactionId: str
    accountId: str
    transactionType: str = Field(description="DEBIT or CREDIT.")
    amount: Decimal
    processedAt: datetime
    balanceBefore: Decimal | None
    balanceAfter: Decimal | None
    description: str | None

class TransactionsOutput(BaseModel):
    transactions: list[TransactionFacts] = Field(description="Transactions of the complaint's account, "
                                                             "oldest first. Empty if none.")

class FeeFacts(BaseModel):
    feeId: str
    accountId: str
    transactionId: str | None = Field(description="The transaction that caused the fee, if known.")
    feeType: str = Field(description="e.g. Overdraft, Maintenance, Wire.")
    amount: Decimal
    chargedAt: datetime
    reversed: bool

class FeesOutput(BaseModel):
    fees: list[FeeFacts] = Field(description="Fees on the complaint's account, oldest first. Empty if none.")

class StatusHistoryOutput(BaseModel):
    history: list[ComplaintStatusHistoryResponse] = Field(description="Status changes, oldest first.")


# ===== OUTPUTS: POLICIES =====

class PolicyDocumentFacts(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    policyId: str
    policyName: str
    versionNumber: str | None
    effectiveDate: date | None
    status: str | None

class PolicySectionFacts(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sectionId: str
    policyId: str
    sectionTitle: str | None
    sectionText: str | None

class PolicyChunk(BaseModel):
    number: int = Field(description="Rank of the chunk in this search, 1 = best. Cite the chunkId, not this.")
    chunkId: str = Field(description="Cite the chunk with this id in brackets, e.g. [a4f39fce3fbd].")
    sourceId: str = Field(description="The policy the chunk comes from, e.g. KB-002 or BUL-2026-01.")
    title: str
    text: str = Field(description="The exact policy text. Quote it, never reword it as a citation.")
    score: float = Field(description="Cross-encoder relevance score, higher is better.")

class PolicySearchOutput(BaseModel):
    chunks: list[PolicyChunk] = Field(description="Policy evidence only, no generated answer. "
                                                  "Empty means no policy was found.")


# ===== ERRORS =====

class ToolError(BaseModel):
    """What every tool returns instead of its output when it can't answer. Codes are in tool_error_matrix.csv."""
    code: str = Field(description="e.g. COMPLAINT_NOT_FOUND, NO_ACCOUNT_LINKED, NOT_ALLOWED, DEPENDENCY_UNAVAILABLE.")
    message: str = Field(description="What went wrong, without personal data.")
    nextStep: str = Field(description="What the agent should do now, e.g. stop and refer to the analyst.")


# ===== AGENT OUTPUT (not a tool) =====
# AgentAnswer is what the model fills in when it calls submitRecommendation (agent/investigationAgent.py).
# The code then adds the complaint id and the label, the model doesn't choose those.
# The workflow saves the draft as a recommendation row linked to the analyst's investigation.

class AgentAnswer(BaseModel):
    recommendationText: str = Field(min_length=1,
                                    description="What the analyst should do next and why, in your own words. "
                                                "Cite policy chunks by chunkId in brackets, e.g. [a4f39fce3fbd].")
    factsUsed: list[str] = Field(description="The facts the text relies on, each with where it came from, "
                                             "e.g. 'FEE003: Overdraft fee 45.00, not reversed'.")
    citedChunkIds: list[str] = Field(description="chunkId of every policy chunk cited in the text.")
    needsHumanApproval: bool = Field(description="True when the action is sensitive, e.g. a refund, a fee "
                                                 "reversal, compensation or suspected fraud.")
    confidenceScore: float = Field(ge=0, le=100, description="0 to 100: how well the facts and the policy "
                                                             "support the recommendation.")

class RecommendationDraft(AgentAnswer):
    complaintId: str
    label: Literal["System-generated"] = "System-generated"
