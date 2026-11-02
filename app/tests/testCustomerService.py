import unittest

from models.models import Customer
from models.Enums import CustomerSegment
from services.customerService import CustomerService

# Fake repository: keeps customers in a dict instead of the database
class FakeCustomerRepository:

    def __init__(self):
        self.customers = {
            "CUS001": Customer(customerId="CUS001", firstName="William", lastName="Test",
                               email="old@email.com", segment=CustomerSegment.RETAIL)
        }
        self.committed = False

    def getById(self, customerId):
        return self.customers.get(customerId)

    def updateCustomerEmail(self, customerId, newEmail):
        customer = self.customers.get(customerId)
        if customer is None:
            return 0
        customer.email = newEmail
        return 1

    def commitChanges(self):
        self.committed = True

# Same fake, but the update finds no row (customer deleted between the two steps)
class FakeRepositoryUpdateFails(FakeCustomerRepository):

    def updateCustomerEmail(self, customerId, newEmail):
        return 0

class TestCustomerService(unittest.TestCase):

    def setUp(self):
        self.repo = FakeCustomerRepository()
        self.service = CustomerService(self.repo)

    def testGetCustomer(self):
        customer = self.service.getCustomer("CUS001")
        self.assertEqual(customer.firstName, "William")

    def testGetMissingCustomerRaises(self):
        with self.assertRaises(ValueError):
            self.service.getCustomer("NOPE")

    def testEditEmail(self):
        customer = self.service.editCustomerEmail("CUS001", "new@email.com")

        self.assertEqual(customer.email, "new@email.com")
        self.assertTrue(self.repo.committed)

    def testEditEmailMissingCustomer(self):
        with self.assertRaises(ValueError):
            self.service.editCustomerEmail("NOPE", "new@email.com")

        self.assertFalse(self.repo.committed)

    def testEditEmailUpdateFails(self):
        repo = FakeRepositoryUpdateFails()
        service = CustomerService(repo)

        with self.assertRaises(ValueError):
            service.editCustomerEmail("CUS001", "new@email.com")

        self.assertFalse(repo.committed)

if __name__ == "__main__":
    unittest.main()
