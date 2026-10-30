from sqlalchemy.orm import Session
from sqlalchemy import select, update, insert
from models.models import Complaint, ComplaintStatusHistory
from models.Enums import ComplaintCategory, ComplaintPriority


class ComplaintStatusHistoryRepository:
    session:Session
    def __init__(self, session):
        self.session = session

    def addStatusHistory(self, newStatus, complaintId):
        # TODO
        print()