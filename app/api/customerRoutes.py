from fastapi import APIRouter, Depends, HTTPException
from dependencies import getCustomerService
from services.customerService import CustomerService
from schemas.customerSchemas import CustomerResponse, CustomerEmailUpdate, CustomerCreateBody

router = APIRouter(prefix="/customers", tags=["customers"])

@router.get("/{customerId}", response_model=CustomerResponse)
def getCustomer(customerId: str, 
                customerService: 
                    CustomerService = Depends(getCustomerService)):
    try:
        return customerService.getCustomer(customerId)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.patch("/{customerId}/email", 
              response_model=CustomerResponse)
def updateCustomerEmail(customerId: str, body: CustomerEmailUpdate, customerService: CustomerService = Depends(getCustomerService)):
    try:
        return customerService.editCustomerEmail(customerId, body.email)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/", 
             response_model=CustomerResponse, 
             status_code=201)
def createCustomer(body:CustomerCreateBody, 
                   customerService:CustomerService = Depends(getCustomerService)):
    try:
        return customerService.createCustomer(
            firstName=body.firstName,
            lastName=body.lastName,
            email=body.email,
            phoneNumber=body.phoneNumber,
            segment=body.segment
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
