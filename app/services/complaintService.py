from repositories.complaintRepositories import ComplaintRepository
from services.complaintStatusHistoryService import ComplaintStatusHistoryService
from services.customerService import CustomerService
from models.Enums import allowedStatusTransition, ComplaintStatus, ComplaintPriority, ComplaintCategory, ComplaintChannel
from errors import ComplaintNotFoundError, InvalidStatusTransitionError, InvalidInputError, NoAccountLinkedError
class ComplaintService:
    complaintRepository:ComplaintRepository
    complaintStatusHistoryService:ComplaintStatusHistoryService
    customerService:CustomerService
    def __init__(self, complaintRepository:ComplaintRepository, complaintStatusHistoryService:ComplaintStatusHistoryService, customerService:CustomerService):
        self.complaintRepository = complaintRepository
        self.complaintStatusHistoryService = complaintStatusHistoryService
        self.customerService = customerService

    def getComplaint(self, complaintId:str):
        complaint = self.complaintRepository.getComplaintById(complaintId)
        if complaint is None:
            raise ComplaintNotFoundError(f"Complaint Id not found {complaintId}")
        return complaint

    def getLinkedAccountId(self, complaintId:str):
        # the account the complaint is about, a complaint can also be about no account (e.g. a service delay)
        complaint = self.getComplaint(complaintId)
        if complaint.accountId is None:
            raise NoAccountLinkedError(f"Complaint {complaintId} is not linked to an account.")
        return complaint.accountId


    def getAllComplaints(self):
        # empty list is fine, it just means there are no complaints yet
        return self.complaintRepository.getComplaints()

    def createComplaint(self, customerId:str, channel:ComplaintChannel, category:ComplaintCategory, complaintText:str, priority:ComplaintPriority | None, assignedAnalystId:str):
        if not complaintText.strip():
            raise InvalidInputError("Complaint text cannot be empty")

        # raises CustomerNotFoundError if the customer is not in the db
        self.customerService.getCustomer(customerId)

        lastComplaintId = self.complaintRepository.getLastComplaintId()
        newComplaintId = self.generateNewComplaintId(lastComplaintId)
        complaint = self.complaintRepository.addComplaint(
            complaintId=newComplaintId,
            customerId=customerId,
            channel=channel,
            category=category,
            complaintText=complaintText,
            priority=priority,
            status=ComplaintStatus.OPEN,
            assignedAnalystId=assignedAnalystId
        )

        # first history row, a new complaint always starts as OPEN
        self.complaintStatusHistoryService.addComplaintStatusHistory(newComplaintId, None, ComplaintStatus.OPEN, assignedAnalystId)

        self.complaintRepository.commitChanges()
        return complaint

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
            raise InvalidStatusTransitionError(f"Cannot move complaint from {complaint.status.value} to {newStatusVar.value}")

        # save it before the update, updateStatus also changes complaint.status
        oldStatus = complaint.status

        result = self.complaintRepository.updateStatus(complaintId, newStatusVar)

        if result <= 0:
            raise ValueError("Could not update complaint status")

        statusHistory = self.complaintStatusHistoryService.addComplaintStatusHistory(complaintId, oldStatus, newStatusVar, changedBy, comments)

        self.complaintRepository.commitChanges()
        return statusHistory

    def updateAssignedAnalyst(self, complaintId:str, analystId:str):
        # check type is str
        complaint = self.getComplaint(complaintId)

        result = self.complaintRepository.updateAssignedAnalystId(complaintId, analystId)
        if result <= 0:
            raise ValueError("could not update analyst Id")
        self.complaintRepository.commitChanges()

    def isStatusAllowed(self, complaintStatus:ComplaintStatus, newStatus:ComplaintStatus):
        return newStatus in allowedStatusTransition[complaintStatus]

    def generateNewComplaintId(self, lastComplaintId:str | None):
        # ids look like CMP001, CMP002 ...
        if lastComplaintId is None:
            return "CMP001"
        number = int(lastComplaintId[3:])
        return f"CMP{number + 1:03d}"
