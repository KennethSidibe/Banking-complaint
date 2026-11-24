import os
import sys
from datetime import date

from sqlalchemy.orm import Session

from database.databaseManager import engine
from models.models import Base, Customer, Account, Employee, Complaint, ComplaintStatusHistory
from models.Enums import (CustomerSegment, AccountType, AccountStatus, EmployeeRole, ComplaintChannel,
                          ComplaintCategory, ComplaintPriority, ComplaintStatus)

# Builds the empty MySQL database that GitHub Actions starts for the tests (.github/workflows/tests.yml).
# Creates the tables from models/models.py, then adds made-up rows with the ids the older tests read
# (testModels.py, testRepositories.py, testComplaintService.py): CUS001, CMP001, EMP001, EMP002.
# The other tests add their own 900s rows (tests/fakeData.py) and roll them back.
# run from app/: python -m tests.seedCiDatabase

# GitHub sets CI=true. Without this check, running it on your machine would write into the course database
if os.getenv("CI") != "true":
    sys.exit("seedCiDatabase only runs in CI (CI=true), never on the course database")

Base.metadata.create_all(engine)

with Session(engine) as session:
    session.add(Customer(customerId="CUS001", firstName="Ci", lastName="Customer One",
                         segment=CustomerSegment.RETAIL, email="ci.one@email.com"))
    session.add(Customer(customerId="CUS002", firstName="Ci", lastName="Customer Two",
                         segment=CustomerSegment.PREMIER, email="ci.two@email.com"))
    session.add(Employee(employeeId="EMP001", firstName="Ci", lastName="Analyst One",
                         email="ci.analyst1@bank.com", role=EmployeeRole.ANALYST))
    session.add(Employee(employeeId="EMP002", firstName="Ci", lastName="Analyst Two",
                         email="ci.analyst2@bank.com", role=EmployeeRole.ANALYST))
    session.add(Employee(employeeId="EMP003", firstName="Ci", lastName="Supervisor",
                         email="ci.supervisor@bank.com", role=EmployeeRole.SUPERVISOR))
    # the complaints and accounts point at these rows, so they must be in the database first
    session.flush()

    session.add(Account(accountId="ACC001", customerId="CUS001", accountType=AccountType.CHEQUING,
                        accountNumber="10000001", status=AccountStatus.ACTIVE, openedDate=date(2024, 1, 1)))
    session.add(Account(accountId="ACC002", customerId="CUS002", accountType=AccountType.SAVINGS,
                        accountNumber="10000002", status=AccountStatus.ACTIVE, openedDate=date(2024, 1, 1)))
    session.add(Complaint(complaintId="CMP001", customerId="CUS001", channel=ComplaintChannel.EMAIL,
                          category=ComplaintCategory.FEE_DISPUTE, complaintText="Made-up CI complaint: fee charged twice",
                          priority=ComplaintPriority.LOW, status=ComplaintStatus.OPEN, assignedAnalystId="EMP001"))
    session.add(Complaint(complaintId="CMP002", customerId="CUS002", channel=ComplaintChannel.PHONE,
                          category=ComplaintCategory.CARD_ISSUE, complaintText="Made-up CI complaint: card blocked",
                          priority=ComplaintPriority.MEDIUM, status=ComplaintStatus.IN_PROGRESS, assignedAnalystId="EMP002"))
    session.flush()

    session.add(ComplaintStatusHistory(complaintId="CMP001", oldStatus=None, newStatus=ComplaintStatus.OPEN,
                                       changedBy="EMP001", comments="Complaint received"))
    session.add(ComplaintStatusHistory(complaintId="CMP002", oldStatus=None, newStatus=ComplaintStatus.OPEN,
                                       changedBy="EMP002", comments="Complaint received"))
    session.add(ComplaintStatusHistory(complaintId="CMP002", oldStatus=ComplaintStatus.OPEN,
                                       newStatus=ComplaintStatus.IN_PROGRESS, changedBy="EMP002",
                                       comments="Investigation started"))
    session.commit()

print("CI database ready: tables created, made-up rows added")
