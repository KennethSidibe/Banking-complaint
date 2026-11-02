from sqlalchemy.orm import Session
from sqlalchemy import update, select
from models.models import Customer, CustomerSegment

class CustomerRepository:
    session:Session
    
    def __init__(self, session: Session):
        self.session = session

    def getById(self, customerId):
        return self.session.get(Customer, customerId)

    def getCustomers(self):
        # TODO write a func to get all customers
        print()

    def addCustomer(self, customerId, firstName, lastName, segment:CustomerSegment, email:str, phoneNumber:str | None = None):
        customer = Customer(
            customerId=customerId,
            firstName=firstName,
            lastName=lastName,
            segment=segment,
            email=email,
            phoneNumber=phoneNumber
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

    def getLastCustomerId(self):
        return self.session.scalars(
            select(Customer.customerId)
            .order_by(Customer.customerId.desc())
            .limit(1)
            ).first()

    def commitChanges(self):
        self.session.commit()