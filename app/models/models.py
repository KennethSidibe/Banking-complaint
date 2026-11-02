

from models.Enums import CustomerSegment, AccountStatus, AccountType, ComplaintCategory, ComplaintPriority, ComplaintStatus, EmployeeRole, ComplaintChannel
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Text, ForeignKey, Enum as SqlEnum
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


if __name__ == "__main__":
    from sqlalchemy import select
    from sqlalchemy.orm import Session
    from database.databaseManager import engine

    with Session(engine) as session:
        employees = session.scalars(select(Employee)).all()
        print(len(employees), "employees")
        print(employees[0].employeeId, employees[0].firstName, employees[0].role)