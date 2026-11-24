from repositories.serviceRequestRepository import ServiceRequestRepository

class ServiceRequestService:
    serviceRequestRepository:ServiceRequestRepository
    def __init__(self, serviceRequestRepository:ServiceRequestRepository):
        self.serviceRequestRepository = serviceRequestRepository

    def getServiceRequestsForCustomer(self, customerId:str):
        # empty list is fine, most customers have no service request
        return self.serviceRequestRepository.getByCustomerId(customerId)
