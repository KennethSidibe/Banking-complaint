from repositories.customerRepositories import CustomerRepository
from models.Enums import CustomerSegment
from errors import CustomerNotFoundError

class CustomerService:
    customerRepository:CustomerRepository
    def __init__(self, customerRepository):
        self.customerRepository = customerRepository

    def getCustomer(self, customerId):
        customer = self.customerRepository.getById(customerId)
        if customer is None:
            raise CustomerNotFoundError(f"Customer {customerId} not found")
        return customer

    def getCustomerWithoutContactDetails(self, customerId):
        customer = self.customerRepository.getByIdWithoutContactDetails(customerId)
        if customer is None:
            raise CustomerNotFoundError(f"Customer {customerId} not found")
        return customer

    def createCustomer(self, firstName:str, lastName:str, email:str, phoneNumber:str | None, segment:CustomerSegment):

        # Check email

        # check phoneNumber

        # Check segment
        
        lastCustomerId = self.customerRepository.getLastCustomerId()
        newCustomerId = self.generateNewCustomerId(lastCustomerId)
        customer = self.customerRepository.addCustomer(
            customerId=newCustomerId,
            firstName=firstName,
            lastName=lastName,
            segment=segment,
            email=email,
            phoneNumber=phoneNumber
        )

        # TODO must add check before commit

        self.customerRepository.commitChanges()
        return customer

    def editCustomerEmail(self, customerId, newEmail):
        # TO-DO Check email func
        customer = self.getCustomer(customerId)

        rowCount = self.customerRepository.updateCustomerEmail(customerId, newEmail)
        if rowCount <= 0:
            raise ValueError(f"Could not update customer email")
        
        self.customerRepository.commitChanges()
        return customer

    # def editCustomerSegment(self, customerId)

    def getCustomers(self):
        # TODO write func to getAll customers
        print()

    def generateNewCustomerId(self, lastCustomerId:str | None):
        # ids look like CUS001, CUS002 ...
        if lastCustomerId is None:
            return "CUS001"
        number = int(lastCustomerId[3:])
        return f"CUS{number + 1:03d}"

    # def checkEmail(self, email:str) -> Bool
        