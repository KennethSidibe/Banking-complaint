from sqlalchemy.orm import Session
from sqlalchemy import select
from models.models import ServiceRequest

class ServiceRequestRepository:
    session:Session

    def __init__(self, session:Session):
        self.session = session

    def getByCustomerId(self, customerId:str):
        # newest first
        return self.session.scalars(
            select(ServiceRequest)
            .where(ServiceRequest.customerId == customerId)
            .order_by(ServiceRequest.createdAt.desc(), ServiceRequest.requestId)
        ).all()
