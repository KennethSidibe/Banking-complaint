from sqlalchemy.orm import Session, load_only
from sqlalchemy import update, select
from models.models import Customer, CustomerSegment

class CustomerRepository:
    session:Session
    
    def __init__(self, session: Session):
        self.session = session

    def getById(self, customerId):
        return self.session.get(Customer, customerId)

    def getByIdWithoutContactDetails(self, customerId):
        # never asks MySQL for email or phone_number: the agent's account isn't allowed to read them
        return self.session.scalars(
            select(Customer)
            .options(load_only(Customer.firstName, Customer.lastName, Customer.segment, Customer.dateCreated))
            .where(Customer.customerId == customerId)
        ).first()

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