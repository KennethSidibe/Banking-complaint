from fastapi import APIRouter, Depends
from dependencies import getCustomerService
from services.customerService import CustomerService
from schemas.customerSchemas import CustomerResponse, CustomerEmailUpdate, CustomerCreateBody

router = APIRouter(prefix="/customers", tags=["customers"])

# no try/except here: CustomerNotFoundError is turned into a 404 by errorHandlers.py

@router.get("/{customerId}", response_model=CustomerResponse)
def getCustomer(customerId: str,
                customerService:
                    CustomerService = Depends(getCustomerService)):
    return customerService.getCustomer(customerId)

@router.patch("/{customerId}/email",
              response_model=CustomerResponse)
def updateCustomerEmail(customerId: str, body: CustomerEmailUpdate, customerService: CustomerService = Depends(getCustomerService)):
    return customerService.editCustomerEmail(customerId, body.email)

@router.post("/",
             response_model=CustomerResponse,
             status_code=201)
def createCustomer(body:CustomerCreateBody,
                   customerService:CustomerService = Depends(getCustomerService)):
    return customerService.createCustomer(
        firstName=body.firstName,
        lastName=body.lastName,
        email=body.email,
        phoneNumber=body.phoneNumber,
        segment=body.segment
    )
