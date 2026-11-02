from repositories.complaintRepositories import ComplaintRepository
from services.complaintStatusHistoryService import ComplaintStatusHistoryService
from models.Enums import allowedStatusTransition, ComplaintStatus, ComplaintPriority, ComplaintCategory
class ComplaintService:
    complaintRepository:ComplaintRepository
    complaintStatusHistoryService:ComplaintStatusHistoryService
    def __init__(self, complaintRepository:ComplaintRepository, complaintStatusHistoryService:ComplaintStatusHistoryService):
        self.complaintRepository = complaintRepository
        self.complaintStatusHistoryService = complaintStatusHistoryService

    def getComplaint(self, complaintId:str):
        complaint = self.complaintRepository.getComplaintById(complaintId)
        if complaint is None:
            raise ValueError(f"Complaint Id not found {complaintId}")
        return complaint
        

    def getAllComplaints(self):
        complaints = self.complaintRepository.getComplaints()
        if len(complaints) <= 0:
            raise ValueError("Could not retrieve complaints")
        return complaints

    def updateComplaintCategory(self, complaintId:str, newCategory:ComplaintCategory):
        complaint = self.getComplaint(complaintId)
        
        # converts to a compl Category. Raises Value Error if newCategory invalid
        category = ComplaintCategory(newCategory)

        result = self.complaintRepository.updateComplaintCategory(complaintId, category)
        if result <= 0:
            raise ValueError("Could not update complaint category")

        self.complaintRepository.commitChanges()
    
    def updateComplaintStatus(self, complaintId, newStatus:ComplaintStatus, changedBy:str, comments:str | None = None):
        complaint = self.getComplaint(complaintId)

        # converts to a compl Status. Raises Value Error if newStatus invalid
        newStatusVar = ComplaintStatus(newStatus)

        if self.isStatusAllowed(complaint.status, newStatusVar) == False:
            raise ValueError("Wrong status transition or invalid Status provided")

        # save it before the update, updateStatus also changes complaint.status
        oldStatus = complaint.status

        result = self.complaintRepository.updateStatus(complaintId, newStatusVar)

        if result <= 0:
            raise ValueError("Could not update complaint status")

        self.complaintStatusHistoryService.addComplaintStatusHistory(complaintId, oldStatus, newStatusVar, changedBy, comments)

        self.complaintRepository.commitChanges()

    def updateAssignedAnalyst(self, complaintId:str, analystId:str):
        # check type is str
        complaint = self.getComplaint(complaintId)

        result = self.complaintRepository.updateAssignedAnalystId(complaintId, analystId)
        if result <= 0:
            raise ValueError("could not update analyst Id")
        self.complaintRepository.commitChanges()

    def isStatusAllowed(self, complaintStatus:ComplaintStatus, newStatus:ComplaintStatus):
        return newStatus in allowedStatusTransition[complaintStatus]
