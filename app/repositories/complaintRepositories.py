from sqlalchemy.orm import Session
from sqlalchemy import select, update
from models.models import Complaint
from models.Enums import ComplaintCategory, ComplaintPriority, ComplaintStatus, ComplaintChannel

class ComplaintRepository:
    session : Session
    
    def __init__(self, session:Session):
        self.session = session

    def getComplaintById(self, complaintId):
        return self.session.get(Complaint, complaintId)

    def getComplaints(self):
        return self.session.scalars(select(Complaint)).all()

    def addComplaint(self, complaintId, customerId, channel:ComplaintChannel, category:ComplaintCategory, complaintText:str, priority:ComplaintPriority | None, status:ComplaintStatus, assignedAnalystId:str):
        complaint = Complaint(
            complaintId=complaintId,
            customerId=customerId,
            channel=channel,
            category=category,
            complaintText=complaintText,
            priority=priority,
            status=status,
            assignedAnalystId=assignedAnalystId
        )
        self.session.add(complaint)
        return complaint

    def getLastComplaintId(self):
        return self.session.scalars(
            select(Complaint.complaintId)
            .order_by(Complaint.complaintId.desc())
            .limit(1)
            ).first()

    def updateComplaintCategory(self, complaintId, newCategory:ComplaintCategory):
        result = self.session.execute(
            update(Complaint)
            .where(Complaint.complaintId == complaintId)
            .values(category=newCategory)
        )
        return result.rowcount

    def updateStatus(self, complaintId, newStatus:ComplaintStatus):
        result = self.session.execute(
            update(Complaint)
            .where(Complaint.complaintId == complaintId)
            .values(status=newStatus)
        )
        return result.rowcount

    def updateAssignedAnalystId(self, complaintId, newAnalystId:str):
        result = self.session.execute(
            update(Complaint)
            .where(Complaint.complaintId == complaintId)
            .values(assignedAnalystId=newAnalystId)
        )
        return result.rowcount

    def commitChanges(self):
        self.session.commit()


