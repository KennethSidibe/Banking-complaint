from repositories.customerRepositories import CustomerRepository

class CustomerService:
    customerRepository:CustomerRepository
    def __init__(self, customerRepository):
        self.customerRepository = customerRepository

    def getCustomer(self, customerId):
        customer = self.customerRepository.getById(customerId)
        if customer is None:
            raise ValueError(f"Customer {customerId} not found")
        return customer

    # def createCustomer(self, ) 

    def editCustomerEmail(self, customerId, newEmail):
        # TO-DO Check email func
        customer = self.customerRepository.getById(customerId)
        if customer is None:
            raise ValueError(f"Customer {customerId} not found")
        rowCount = self.customerRepository.updateCustomerEmail(customerId, newEmail)
        if rowCount <= 0:
            raise ValueError(f"Could not update customer email")
        
        self.customerRepository.commitChanges()
        return customer

    # def editCustomerSegment(self, customerId)

    # def checkEmail(self, email:str) -> Bool
        