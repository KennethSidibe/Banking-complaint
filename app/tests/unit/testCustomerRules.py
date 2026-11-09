import pytest

from models.models import Customer
from models.Enums import CustomerSegment
from errors import CustomerNotFoundError

# happy

def testExistingCustomerIsFound(customerService):
    assert customerService.getCustomer("CUS900").firstName == "William"

def testNewCustomerIsSavedWithTheNextId(customerService, readSaved):
    customer = customerService.createCustomer("Jane", "Doe", "jane@email.com", None, CustomerSegment.RETAIL)

    assert customer.customerId == "CUS901"
    assert readSaved(Customer, "CUS901").email == "jane@email.com"

def testEmailChangeIsSaved(customerService, readSaved):
    customerService.editCustomerEmail("CUS900", "new@email.com")

    assert readSaved(Customer, "CUS900").email == "new@email.com"

# boundary: id generation

@pytest.mark.parametrize("lastId, newId", [
    (None, "CUS001"),
    ("CUS001", "CUS002"),
    ("CUS009", "CUS010"),
    ("CUS099", "CUS100"),
])
def testNextCustomerIdFollowsTheLastOne(lastId, newId, customerService):
    assert customerService.generateNewCustomerId(lastId) == newId

# failure: missing customer

@pytest.mark.parametrize("customerId", ["NOPE", ""])
def testMissingCustomerIsReported(customerId, customerService):
    with pytest.raises(CustomerNotFoundError):
        customerService.getCustomer(customerId)

def testEmailChangeForMissingCustomerIsNotSaved(customerService):
    with pytest.raises(CustomerNotFoundError):
        customerService.editCustomerEmail("NOPE", "new@email.com")

def testEmailChangeThatUpdatesNoRowIsNotSaved(customerService, customerRepository, readSaved):
    # the customer exists when checked but the update finds no row (deleted in between)
    customerRepository.updateCustomerEmail = lambda customerId, newEmail: 0

    with pytest.raises(ValueError):
        customerService.editCustomerEmail("CUS900", "new@email.com")

    assert readSaved(Customer, "CUS900").email == "old@email.com"
