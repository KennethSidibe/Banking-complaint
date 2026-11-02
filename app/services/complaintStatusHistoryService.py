from repositories.complaintStatusHistoryRepository import ComplaintStatusHistoryRepository
from models.Enums import allowedStatusTransition, ComplaintStatus

class ComplaintStatusHistoryService:
    complaintStatusHistoryRepository:ComplaintStatusHistoryRepository
    def __init__(self, complaintStatusHistoryRepository:ComplaintStatusHistoryRepository):
        self.complaintStatusHistoryRepository = complaintStatusHistoryRepository

    def getComplaintStatusHistory(self, complaintStatusHistoryId:int):
        statusHistory = self.complaintStatusHistoryRepository.getStatusHistoryById(complaintStatusHistoryId)
        if statusHistory is None:
            raise ValueError(f"Status history Id not found {complaintStatusHistoryId}")
        return statusHistory

    def getHistoryForComplaint(self, complaintId:str):
        # empty list is fine, a complaint can have no history yet
        return self.complaintStatusHistoryRepository.getStatusHistoryByComplaintId(complaintId)

    def addComplaintStatusHistory(self, complaintId:str, oldStatus:ComplaintStatus | None, newStatus:ComplaintStatus, changedBy:str, comments:str | None = None):
        # converts to a compl Status. Raises Value Error if newStatus invalid
        newStatusVar = ComplaintStatus(newStatus)

        # no old status means the complaint was just created, so it has to start as OPEN
        if oldStatus is None:
            if newStatusVar != ComplaintStatus.OPEN:
                raise ValueError("First status of a complaint has to be OPEN")
            oldStatusVar = None
        else:
            oldStatusVar = ComplaintStatus(oldStatus)
            if newStatusVar not in allowedStatusTransition[oldStatusVar]:
                raise ValueError("Wrong status transition or invalid Status provided")

        if not changedBy:
            raise ValueError("changedBy employee Id is required")

        statusHistory = self.complaintStatusHistoryRepository.addStatusHistory(complaintId, oldStatusVar, newStatusVar, changedBy, comments)
        self.complaintStatusHistoryRepository.commitChanges()
        return statusHistory
