# Errors the app knows about (specs/error_catalog.md)
# Each one carries its own code and status code, so errorHandlers can turn any of them
# into the same json shape. They inherit from ValueError so the old service tests
# (assertRaises(ValueError)) still pass.

class AppError(ValueError):
    code = "INTERNAL_ERROR"
    statusCode = 500

class CustomerNotFoundError(AppError):
    code = "CUSTOMER_NOT_FOUND"
    statusCode = 404

class ComplaintNotFoundError(AppError):
    code = "COMPLAINT_NOT_FOUND"
    statusCode = 404

# not in the catalog, added the same way as customer / complaint
class EmployeeNotFoundError(AppError):
    code = "EMPLOYEE_NOT_FOUND"
    statusCode = 404

# not in the catalog either
class StatusHistoryNotFoundError(AppError):
    code = "STATUS_HISTORY_NOT_FOUND"
    statusCode = 404

# not in the catalog either, unknown job id on GET /rag/questions/{jobId}
class RagJobNotFoundError(AppError):
    code = "RAG_JOB_NOT_FOUND"
    statusCode = 404

# not in the catalog either, raised by the agent's lookup tools (agent/tools.py)
class NoAccountLinkedError(AppError):
    code = "NO_ACCOUNT_LINKED"
    statusCode = 404

class AccountNotFoundError(AppError):
    code = "ACCOUNT_NOT_FOUND"
    statusCode = 404

class PolicyNotFoundError(AppError):
    code = "POLICY_NOT_FOUND"
    statusCode = 404

class PolicySectionNotFoundError(AppError):
    code = "POLICY_SECTION_NOT_FOUND"
    statusCode = 404

# not in the catalog either, the investigation agent (api/agentRoutes.py)
class AgentJobNotFoundError(AppError):
    code = "AGENT_JOB_NOT_FOUND"
    statusCode = 404

# the job has no draft waiting for a human (still running, already done, failed or rejected)
class AgentJobNotAwaitingApprovalError(AppError):
    code = "AGENT_JOB_NOT_AWAITING_APPROVAL"
    statusCode = 409

# only an analyst can have an investigation, so only an analyst can ask the agent for a draft
class NotAnAnalystError(AppError):
    code = "NOT_AN_ANALYST"
    statusCode = 422

# the cost guardrails in agent/agentConfig.py (daily OpenAI budget, queue full)
class AgentBudgetExceededError(AppError):
    code = "AGENT_BUDGET_EXCEEDED"
    statusCode = 429

class InvalidStatusTransitionError(AppError):
    code = "INVALID_STATUS_TRANSITION"
    statusCode = 409

# the request is well formed but breaks a business rule 
# (empty complaint text, unknown customer id...)
class InvalidInputError(AppError):
    code = "VALIDATION_ERROR"
    statusCode = 422
