from pydantic import BaseModel, ConfigDict
from models.Enums import CustomerSegment

class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    customerId: str
    firstName: str
    lastName: str
    segment: CustomerSegment
    email: str | None
    phoneNumber: str | None

class CustomerEmailUpdate(BaseModel):
    email: str

class CustomerCreateBody (BaseModel):
    firstName:str
    lastName:str
    email:str
    segment:CustomerSegment
    phoneNumber:str | None = None