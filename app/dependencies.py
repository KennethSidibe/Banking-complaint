from fastapi import Depends
from sqlalchemy.orm import Session
from database.databaseManager import engine, agentEngine
from repositories.customerRepositories import CustomerRepository
from repositories.complaintRepositories import ComplaintRepository
from repositories.complaintStatusHistoryRepository import ComplaintStatusHistoryRepository
from repositories.employeeRepository import EmployeeRepository
from services.customerService import CustomerService
from services.complaintService import ComplaintService
from services.complaintStatusHistoryService import ComplaintStatusHistoryService
from services.employeeService import EmployeeService
from services.ragService import RagService
from services.agentService import AgentService
from agent import agentConfig
from agent.usageBudget import UsageBudget

# one RagService for the whole app, not one per request like the others:
# it keeps the jobs and the loaded models between requests
ragService = RagService()

def getSession():
    with Session(engine) as session:
        yield session

def getCustomerService(session: Session = Depends(getSession)):
    return CustomerService(CustomerRepository(session))

def getEmployeeService(session: Session = Depends(getSession)):
    return EmployeeService(EmployeeRepository(session))

def getComplaintStatusHistoryService(session: Session = Depends(getSession)):
    return ComplaintStatusHistoryService(ComplaintStatusHistoryRepository(session))

def getComplaintService(session: Session = Depends(getSession),
                        complaintStatusHistoryService: ComplaintStatusHistoryService = Depends(getComplaintStatusHistoryService),
                        customerService: CustomerService = Depends(getCustomerService)):
    return ComplaintService(ComplaintRepository(session), complaintStatusHistoryService, customerService)

def getRagService():
    return ragService


# ===== THE AGENT'S TOOLS =====

def getToolSession():
    # the agent's MySQL account: SELECT on a few tables only (database/agentAccess.sql)
    with Session(agentEngine) as session:
        yield session

def buildLookupTools(session: Session, policyFunnel=None):
    # the only place that turns a session into tools: tools.py never sees the session or a repository
    # imported here so the API doesn't load the agent code it doesn't use
    from agent.tools import LookupTools
    from repositories.accountRepository import AccountRepository
    from repositories.feeRepository import FeeRepository
    from repositories.policyRepository import PolicyRepository
    from repositories.serviceRequestRepository import ServiceRequestRepository
    from repositories.transactionRepository import TransactionRepository
    from services.accountService import AccountService
    from services.feeService import FeeService
    from services.policyService import PolicyService
    from services.serviceRequestService import ServiceRequestService
    from services.toolService import ToolService
    from services.transactionService import TransactionService

    customerService = CustomerService(CustomerRepository(session))
    historyService = ComplaintStatusHistoryService(ComplaintStatusHistoryRepository(session))
    complaintService = ComplaintService(ComplaintRepository(session), historyService, customerService)
    toolService = ToolService(
        complaintService=complaintService,
        customerService=customerService,
        historyService=historyService,
        accountService=AccountService(AccountRepository(session)),
        serviceRequestService=ServiceRequestService(ServiceRequestRepository(session)),
        transactionService=TransactionService(TransactionRepository(session)),
        feeService=FeeService(FeeRepository(session)),
        policyService=PolicyService(PolicyRepository(session)),
        policyFunnel=policyFunnel,
    )
    return LookupTools(toolService)


# ===== THE INVESTIGATION AGENT =====

def buildRecommendationService(session: Session):
    # saves the agent's draft, on the app's normal account (the agent's account can't write)
    from repositories.auditLogRepository import AuditLogRepository
    from repositories.investigationRepository import InvestigationRepository
    from repositories.recommendationRepository import RecommendationRepository
    from services.recommendationService import RecommendationService

    customerService = CustomerService(CustomerRepository(session))
    historyService = ComplaintStatusHistoryService(ComplaintStatusHistoryRepository(session))
    complaintService = ComplaintService(ComplaintRepository(session), historyService, customerService)
    return RecommendationService(InvestigationRepository(session), RecommendationRepository(session),
                                 AuditLogRepository(session), complaintService,
                                 EmployeeService(EmployeeRepository(session)))

def getRecommendationService(session: Session = Depends(getSession)):
    return buildRecommendationService(session)

# one AgentService for the whole app, like RagService: it keeps the jobs and the queue.
# The agent runs in a worker thread, outside any request, so it opens its own sessions
agentService = AgentService(
    openToolSession=lambda: Session(agentEngine),
    openAppSession=lambda: Session(engine),
    buildTools=buildLookupTools,
    buildRecommendationService=buildRecommendationService,
    budget=UsageBudget(agentConfig.OPENAI_USAGE_FILE, agentConfig.DAILY_OPENAI_BUDGET_USD),
)

def getAgentService():
    return agentService


# ===== THE MCP SERVER =====

# the policy search models, loaded by the first searchPolicies call and kept for the next ones
# (like AgentService does), otherwise every search would load them again
mcpPolicyFunnel = None

def getMcpTools(session: Session = Depends(getToolSession)):
    # the same tools as the agent, on the agent's read-only MySQL account
    global mcpPolicyFunnel
    tools = buildLookupTools(session, mcpPolicyFunnel)
    yield tools
    # runs after the tool call: keep the models if this call loaded them
    mcpPolicyFunnel = tools.toolService.policyFunnel
