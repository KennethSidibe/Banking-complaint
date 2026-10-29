from enum import Enum

class CustomerSegment(str, Enum):
    RETAIL = "Retail"
    PREMIER = "Premier"
    BUSINESS = "Business"

class AccountStatus(str, Enum):
    ACTIVE = "ACTIVE"
    FROZEN = "FROZEN"
    INACTIVE = "INACTIVE"

class AccountType(str, Enum):
    CHEQUING = "Chequing"
    SAVINGS = "Savings"
    BUSINESS = "Business"

class ComplaintCategory(str, Enum):
    FEE_DISPUTE = "Fee Dispute"
    SERVICE_DELAY = "Service Delay"
    TRANSACTION_ERROR = "Transaction Error"
    ONLINE_BANKING = "Online Banking"
    CARD_ISSUE = "Card Issue"
    FRAUD_CLAIM = "Fraud Claim"
    CUSTOMER_SERVICE = "Customer Service"

class ComplaintPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "CRITICAL"

class ComplaintStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    UNDER_REVIEW = "UNDER_REVIEW"
    CLOSED = "CLOSED"

    def canMoveTo(self, newStatus: "ComplaintStatus") -> bool:
        return newStatus in allowedStatusTransition[self]

allowedStatusTransition = {
    ComplaintStatus.OPEN : {ComplaintStatus.IN_PROGRESS},
    ComplaintStatus.IN_PROGRESS : {ComplaintStatus.UNDER_REVIEW},
    ComplaintStatus.UNDER_REVIEW : {ComplaintStatus.CLOSED},
    ComplaintStatus.CLOSED : set()
}

# old_status and new_status use the same values as the complaint status
ComplaintStatusHistoryOldStatus = ComplaintStatus
ComplaintStatusHistoryNewStatus = ComplaintStatus

class EmployeeRole(str, Enum):
    ANALYST = "Analyst"
    REVIEWER = "Reviewer"
    MANAGER = "Manager"
    SUPERVISOR = "Supervisor"

