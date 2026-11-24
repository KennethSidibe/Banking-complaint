# Everything the agent's tools may read, and nothing else (specs/agent/agent_spec.md).
# agent/tools.py only talks to this class, never to the other services, the repositories or the session.
# Every complaint fact is found through the complaint id, so the agent can't ask about another customer.
# The real rules stay in the services below, this class only passes the calls on.
from datetime import date

from services.accountService import AccountService
from services.complaintService import ComplaintService
from services.complaintStatusHistoryService import ComplaintStatusHistoryService
from services.customerService import CustomerService
from services.feeService import FeeService
from services.policyService import PolicyService
from services.serviceRequestService import ServiceRequestService
from services.transactionService import TransactionService


class ToolService:
    def __init__(self, complaintService:ComplaintService, customerService:CustomerService,
                 historyService:ComplaintStatusHistoryService, accountService:AccountService,
                 serviceRequestService:ServiceRequestService, transactionService:TransactionService,
                 feeService:FeeService, policyService:PolicyService, policyFunnel=None):
        self.complaintService = complaintService
        self.customerService = customerService
        self.historyService = historyService
        self.accountService = accountService
        self.serviceRequestService = serviceRequestService
        self.transactionService = transactionService
        self.feeService = feeService
        self.policyService = policyService
        # the RAG (retriever, rerankers), built by the first searchPolicies call because it loads models
        self.policyFunnel = policyFunnel

    # ===== THE COMPLAINT AND WHAT IS LINKED TO IT =====

    def getComplaint(self, complaintId:str):
        return self.complaintService.getComplaint(complaintId)

    def getCustomer(self, complaintId:str):
        complaint = self.complaintService.getComplaint(complaintId)
        return self.customerService.getCustomerWithoutContactDetails(complaint.customerId)

    def getAccount(self, complaintId:str):
        accountId = self.complaintService.getLinkedAccountId(complaintId)
        return self.accountService.getAccount(accountId)

    def getServiceRequests(self, complaintId:str):
        complaint = self.complaintService.getComplaint(complaintId)
        return self.serviceRequestService.getServiceRequestsForCustomer(complaint.customerId)

    def getTransactions(self, complaintId:str, fromDate:date | None = None, toDate:date | None = None):
        accountId = self.complaintService.getLinkedAccountId(complaintId)
        return self.transactionService.getTransactionsForAccount(accountId, fromDate, toDate)

    def getFees(self, complaintId:str):
        accountId = self.complaintService.getLinkedAccountId(complaintId)
        return self.feeService.getFeesForAccount(accountId)

    def getStatusHistory(self, complaintId:str):
        # an unknown id raises COMPLAINT_NOT_FOUND, it must not look like a complaint with no history
        self.complaintService.getComplaint(complaintId)
        return self.historyService.getHistoryForComplaint(complaintId)

    # ===== POLICIES =====

    def getPolicyDocument(self, policyId:str):
        return self.policyService.getPolicyDocument(policyId)

    def getPolicySection(self, sectionId:str):
        return self.policyService.getPolicySection(sectionId)

    def searchPolicies(self, question:str, maxResults:int):
        # imported here: the RAG brings in torch and langchain, the other tools don't need them
        from RAG.config import CONFIG
        from RAG.contextBuilder import ContextBuilder
        from RAG.pipeline import build_funnel, run_funnel

        if self.policyFunnel is None:
            self.policyFunnel = build_funnel(CONFIG)
        retriever, rerankers = self.policyFunnel

        # retrieval only, no LLM answer: the agent gets the real policy text to cite
        candidates = run_funnel(question, retriever, rerankers)
        return ContextBuilder(CONFIG).select(candidates)[:maxResults]
