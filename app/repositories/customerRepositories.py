from sqlalchemy.orm import Session
from sqlalchemy import update
from models.models import Customer, CustomerSegment

class CustomerRepository:
    session:Session
    
    def __init__(self, session: Session):
        self.session = session

    def getById(self, customerId):
        return self.session.get(Customer, customerId)

    def addCustomer(self, customerId, firstName, lastName, segment:CustomerSegment, email):
        customer = Customer(
            customerId=customerId,
            firstName=firstName,
            lastName=lastName,
            segment=segment,
            email=email
        )
        self.session.add(customer)
        return customer

    def updateCustomerEmail(self, customerId, newEmail):
        result = self.session.execute(
            update(Customer)
            .where(Customer.customerId == customerId)
            .values(email=newEmail)
        )
        return result.rowcount

    def editCustomerSegment(self, editCustomerId, newSegment:CustomerSegment):
        result = self.session.execute(
            update(Customer)
            .where(Customer.customerId==editCustomerId)
            .values(segment=newSegment)
        )
        return result.rowcount

    def commitChanges(self):
        self.session.commit()