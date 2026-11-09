from sqlalchemy.orm import Session
from sqlalchemy import select
from models.models import ComplaintStatusHistory
from models.Enums import ComplaintStatus


class ComplaintStatusHistoryRepository:
    session:Session
    def __init__(self, session:Session):
        self.session = session

    def getStatusHistoryById(self, historyId:int):
        return self.session.get(ComplaintStatusHistory, historyId)

    def getStatusHistoryByComplaintId(self, complaintId:str):
        return self.session.scalars(
            select(ComplaintStatusHistory)
            .where(ComplaintStatusHistory.complaintId == complaintId)
            .order_by(ComplaintStatusHistory.changedAt, ComplaintStatusHistory.historyId)
        ).all()

    def addStatusHistory(self, complaintId:str, oldStatus:ComplaintStatus | None, newStatus:ComplaintStatus, changedBy:str, comments:str | None = None):
        statusHistory = ComplaintStatusHistory(
            complaintId=complaintId,
            oldStatus=oldStatus,
            newStatus=newStatus,
            changedBy=changedBy,
            comments=comments
        )
        self.session.add(statusHistory)
        return statusHistory

    def commitChanges(self):
        self.session.commit()
