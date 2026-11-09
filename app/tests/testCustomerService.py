import unittest

from repositories.customerRepositories import CustomerRepository
from services.customerService import CustomerService
from tests.fakeData import startTestTransaction, endTestTransaction

class TestCustomerService(unittest.TestCase):

    def setUp(self):
        self.connection, self.outerTransaction, self.session = startTestTransaction()
        self.repo = CustomerRepository(self.session)
        self.service = CustomerService(self.repo)

    def tearDown(self):
        endTestTransaction(self.connection, self.outerTransaction, self.session)

    # rollback throws away anything not committed, so what is still there was really saved
    def readSavedEmail(self, customerId):
        self.session.rollback()
        return self.repo.getById(customerId).email

    def testGetCustomer(self):
        customer = self.service.getCustomer("CUS900")
        self.assertEqual(customer.firstName, "William")

    def testGetMissingCustomerRaises(self):
        with self.assertRaises(ValueError):
            self.service.getCustomer("NOPE")

    def testEditEmail(self):
        customer = self.service.editCustomerEmail("CUS900", "new@email.com")

        self.assertEqual(customer.email, "new@email.com")
        self.assertEqual(self.readSavedEmail("CUS900"), "new@email.com")

    def testEditEmailMissingCustomer(self):
        with self.assertRaises(ValueError):
            self.service.editCustomerEmail("NOPE", "new@email.com")

    def testEditEmailUpdateFails(self):
        # the customer exists when checked but the update finds no row (deleted in between)
        self.repo.updateCustomerEmail = lambda customerId, newEmail: 0

        with self.assertRaises(ValueError):
            self.service.editCustomerEmail("CUS900", "new@email.com")

        self.assertEqual(self.readSavedEmail("CUS900"), "old@email.com")

if __name__ == "__main__":
    unittest.main()
