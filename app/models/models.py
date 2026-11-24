

from models.Enums import CustomerSegment, AccountStatus, AccountType, ComplaintCategory, ComplaintPriority, ComplaintStatus, EmployeeRole, ComplaintChannel
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import String, Integer, DateTime, Date, DECIMAL, Boolean, Text, ForeignKey, Enum as SqlEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


"""Helper function to get the values of the enum classes instead of the Name"""
def getValues(enumClass):
        values = []
        for member in enumClass:
            values.append(member.value)
        return values

class Base(DeclarativeBase):
    pass

"""
    columns held by model
        customer_id
        first_name
        last_name
        segment
            Retail
            Premier
            Business
        email
"""

class Customer(Base):
    __tablename__ = "customer"

    customerId: Mapped[str] = mapped_column("customer_id", String(50), primary_key=True)
    firstName: Mapped[str] = mapped_column("first_name", String(100), nullable=False)
    lastName: Mapped[str] = mapped_column("last_name", String(100), nullable=False)
    segment: Mapped[CustomerSegment | None] = mapped_column(
        "segment",
        SqlEnum(CustomerSegment, values_callable=getValues, native_enum=False, length=50),
        nullable=True
    )
    phoneNumber: Mapped[str | None] = mapped_column("phone_number", String(30), nullable=True)
    email: Mapped[str | None] = mapped_column("email", String(255), nullable=True)
    dateCreated: Mapped[datetime | None] = mapped_column("date_created", DateTime, default=datetime.now, nullable=True)


"""
    column held by model
        account_id
        customer_id
        account_type
            Chequing
            Savings
            Business
        account_number
        status
            ACTIVE
            FROZEN
            INACTIVE
"""

class Account(Base):
    __tablename__ = "account"
    accountId : Mapped[str] = mapped_column("account_id", String(50), primary_key=True)
    customerId: Mapped[str] = mapped_column("customer_id", String(50), ForeignKey("customer.customer_id"))
    accountType: Mapped[AccountType] = mapped_column(
        "account_type",
        SqlEnum(
            AccountType,
            values_callable=getValues,
            native_enum=False,
            length=50),
            nullable=False
        )
    accountNumber: Mapped[str] = mapped_column("account_number", String(50))
    status: Mapped[AccountStatus] = mapped_column(
        "status",
        SqlEnum(
        AccountStatus,
        values_callable=getValues,
        native_enum=False,
        length=30),
        nullable=False
    )
    currentBalance: Mapped[Decimal | None] = mapped_column("current_balance", DECIMAL(15, 2), nullable=True)
    openedDate: Mapped[date] = mapped_column("opened_date", Date, nullable=False)

"""
    column held by model
        complaint_id
        customer_id
        received_at
        category
            Fee Dispute
            Service Delay
            Transaction Error
            Online Banking
            Card Issue
            Fraud Claim
            Online Banking
        priority
            Low
            Medium
            High
        status UNIDIRECTIONAL
            OPEN
            ⬇
            IN_PROGRESS
            ⬇
            UNDER_REVIEW
            ⬇
            CLOSED
            
        assigned_analyst_id
"""

class Complaint(Base):
    __tablename__ = "complaint"
    complaintId: Mapped[str] = mapped_column("complaint_id", String(50), primary_key=True)
    customerId: Mapped[str] = mapped_column("customer_id", String(50), ForeignKey("customer.customer_id"))
    # empty when the complaint is not about one account (e.g. a service complaint)
    accountId: Mapped[str | None] = mapped_column("account_id", String(50), ForeignKey("account.account_id"), nullable=True)
    receivedAt: Mapped[datetime] = mapped_column("received_at", DateTime, default=datetime.now)
    category: Mapped[ComplaintCategory] = mapped_column(
        "category",
        SqlEnum(ComplaintCategory,
                values_callable=getValues, native_enum=False, length=100),
        nullable=False
    )
    priority: Mapped[ComplaintPriority | None] = mapped_column(
        "priority",
        SqlEnum(ComplaintPriority, values_callable=getValues, native_enum=False, length=20),
        nullable=True
    )
    status: Mapped[ComplaintStatus] = mapped_column(
        "status",
        SqlEnum(ComplaintStatus, values_callable=getValues, native_enum=False, length=30),
        nullable=False
    )
    channel:Mapped[ComplaintChannel] = mapped_column(
        "channel",
        SqlEnum(ComplaintChannel, values_callable=getValues, native_enum=False, length=50),
        nullable=False
    )
    complaintText:Mapped[str] = mapped_column(
        "complaint_text", 
        Text(),
        nullable=False)
    assignedAnalystId: Mapped[str | None] = mapped_column(
         "assigned_analyst_id",
         String(50),
         ForeignKey("employee.employee_id"),
         nullable=True
        )

"""
    column held by model:
        history_id
        complaint_id
        old_status UNIDIRECTIONAL
            REFER TO COMPLAINT
        new_status UNIDIRECTIONAL
            REFER TO COMPLAINT
        changed_by
        changed_at
        comments
"""


class ComplaintStatusHistory(Base):
    __tablename__ = "complaint_status_history"

    historyId: Mapped[int] = mapped_column(
         "history_id", Integer, 
         primary_key=True, 
         autoincrement=True)
    complaintId: Mapped[str] = mapped_column("complaint_id", String(50), ForeignKey("complaint.complaint_id"), nullable=False)
    oldStatus: Mapped[ComplaintStatus | None] = mapped_column(
        "old_status",
        SqlEnum(ComplaintStatus, values_callable=getValues, native_enum=False, length=30)
    )
    newStatus: Mapped[ComplaintStatus] = mapped_column(
        "new_status",
        SqlEnum(ComplaintStatus, values_callable=getValues, native_enum=False, length=30),
        nullable=False
    )
    changedBy: Mapped[str | None] = mapped_column(
         "changed_by",
         String(50),
         ForeignKey("employee.employee_id"),
         nullable=True)
    changedAt: Mapped[datetime | None] = mapped_column(
         "changed_at",
         DateTime,
         default=datetime.now,
         nullable=True)
    comments: Mapped[str | None] = mapped_column("comments", Text)



"""
    col held by model
        employee_id
        first_name
        last_name
        email
        role
            Analyst
            Reviewer
            Manager
            Supervisor
"""
class Employee(Base):
    __tablename__ = "employee"

    employeeId: Mapped[str] = mapped_column("employee_id", String(50), primary_key=True)
    firstName: Mapped[str] = mapped_column("first_name", String(100), nullable=False)
    lastName: Mapped[str] = mapped_column("last_name", String(100), nullable=False)
    email: Mapped[str | None] = mapped_column("email", String(255), nullable=True)
    role: Mapped[EmployeeRole] = mapped_column(
        "role",
        SqlEnum(EmployeeRole, values_callable=getValues, native_enum=False, length=50),
        nullable=False
    )


# The tables below are only read, by the agent's lookup tools (agent/tools.py)

class ServiceRequest(Base):
    __tablename__ = "service_request"

    requestId: Mapped[str] = mapped_column("request_id", String(50), primary_key=True)
    customerId: Mapped[str | None] = mapped_column("customer_id", String(50), ForeignKey("customer.customer_id"), nullable=True)
    accountId: Mapped[str | None] = mapped_column("account_id", String(50), ForeignKey("account.account_id"), nullable=True)
    requestType: Mapped[str | None] = mapped_column("request_type", String(50), nullable=True)
    status: Mapped[str | None] = mapped_column("status", String(30), nullable=True)
    createdAt: Mapped[datetime | None] = mapped_column("created_at", DateTime, nullable=True)
    closedAt: Mapped[datetime | None] = mapped_column("closed_at", DateTime, nullable=True)


class Transaction(Base):
    __tablename__ = "transactions"

    transactionId: Mapped[str] = mapped_column("transaction_id", String(50), primary_key=True)
    accountId: Mapped[str] = mapped_column("account_id", String(50), ForeignKey("account.account_id"), nullable=False)
    transactionType: Mapped[str] = mapped_column("transaction_type", String(50), nullable=False)
    amount: Mapped[Decimal] = mapped_column("amount", DECIMAL(15, 2), nullable=False)
    processedAt: Mapped[datetime] = mapped_column("processed_at", DateTime, nullable=False)
    balanceBefore: Mapped[Decimal | None] = mapped_column("balance_before", DECIMAL(15, 2), nullable=True)
    balanceAfter: Mapped[Decimal | None] = mapped_column("balance_after", DECIMAL(15, 2), nullable=True)
    description: Mapped[str | None] = mapped_column("description", Text, nullable=True)


class Fee(Base):
    __tablename__ = "fee"

    feeId: Mapped[str] = mapped_column("fee_id", String(50), primary_key=True)
    accountId: Mapped[str] = mapped_column("account_id", String(50), ForeignKey("account.account_id"), nullable=False)
    transactionId: Mapped[str | None] = mapped_column("transaction_id", String(50), ForeignKey("transactions.transaction_id"), nullable=True)
    feeType: Mapped[str] = mapped_column("fee_type", String(50), nullable=False)
    amount: Mapped[Decimal] = mapped_column("amount", DECIMAL(10, 2), nullable=False)
    chargedAt: Mapped[datetime] = mapped_column("charged_at", DateTime, nullable=False)
    reversedFlag: Mapped[bool | None] = mapped_column("reversed_flag", Boolean, nullable=True)


class PolicyDocument(Base):
    __tablename__ = "policy_document"

    policyId: Mapped[str] = mapped_column("policy_id", String(50), primary_key=True)
    policyName: Mapped[str] = mapped_column("policy_name", String(255), nullable=False)
    versionNumber: Mapped[str | None] = mapped_column("version_number", String(20), nullable=True)
    effectiveDate: Mapped[date | None] = mapped_column("effective_date", Date, nullable=True)
    status: Mapped[str | None] = mapped_column("status", String(30), nullable=True)


class PolicySection(Base):
    __tablename__ = "policy_section"

    sectionId: Mapped[str] = mapped_column("section_id", String(50), primary_key=True)
    policyId: Mapped[str] = mapped_column("policy_id", String(50), ForeignKey("policy_document.policy_id"), nullable=False)
    sectionTitle: Mapped[str | None] = mapped_column("section_title", String(255), nullable=True)
    sectionText: Mapped[str | None] = mapped_column("section_text", Text, nullable=True)


# The investigation agent's draft is saved in these two (services/recommendationService.py).
# An investigation belongs to a human analyst, a recommendation belongs to an investigation.

class Investigation(Base):
    __tablename__ = "investigation"

    investigationId: Mapped[str] = mapped_column("investigation_id", String(50), primary_key=True)
    complaintId: Mapped[str] = mapped_column("complaint_id", String(50), ForeignKey("complaint.complaint_id"), nullable=False)
    analystId: Mapped[str] = mapped_column("analyst_id", String(50), ForeignKey("employee.employee_id"), nullable=False)
    startedAt: Mapped[datetime | None] = mapped_column("started_at", DateTime, default=datetime.now, nullable=True)
    # empty while the investigation is still open
    completedAt: Mapped[datetime | None] = mapped_column("completed_at", DateTime, nullable=True)
    investigationSummary: Mapped[str | None] = mapped_column("investigation_summary", Text, nullable=True)


class Recommendation(Base):
    __tablename__ = "recommendation"

    recommendationId: Mapped[str] = mapped_column("recommendation_id", String(50), primary_key=True)
    investigationId: Mapped[str] = mapped_column("investigation_id", String(50), ForeignKey("investigation.investigation_id"), nullable=False)
    recommendationText: Mapped[str | None] = mapped_column("recommendation_text", Text, nullable=True)
    # 0 to 100, e.g. 95.50
    confidenceScore: Mapped[Decimal | None] = mapped_column("confidence_score", DECIMAL(5, 2), nullable=True)
    generatedAt: Mapped[datetime | None] = mapped_column("generated_at", DateTime, default=datetime.now, nullable=True)


# Written by the workflow about the agent (never by the agent: its MySQL account can't touch it).
# One row per agent run, the run's trace is the json in details (services/agentService.py)

class AuditLog(Base):
    __tablename__ = "audit_log"

    auditId: Mapped[int] = mapped_column("audit_id", Integer, primary_key=True, autoincrement=True)
    entityName: Mapped[str] = mapped_column("entity_name", String(100), nullable=False)
    entityId: Mapped[str] = mapped_column("entity_id", String(50), nullable=False)
    actionType: Mapped[str] = mapped_column("action_type", String(50), nullable=False)
    performedBy: Mapped[str | None] = mapped_column("performed_by", String(50), ForeignKey("employee.employee_id"), nullable=True)
    eventTimestamp: Mapped[datetime | None] = mapped_column("event_timestamp", DateTime, default=datetime.now, nullable=True)
    details: Mapped[str | None] = mapped_column("details", Text, nullable=True)


if __name__ == "__main__":
    from sqlalchemy import select
    from sqlalchemy.orm import Session
    from database.databaseManager import engine

    with Session(engine) as session:
        employees = session.scalars(select(Employee)).all()
        print(len(employees), "employees")
        print(employees[0].employeeId, employees[0].firstName, employees[0].role)