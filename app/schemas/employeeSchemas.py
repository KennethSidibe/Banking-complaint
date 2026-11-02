from pydantic import BaseModel, ConfigDict
from models.Enums import EmployeeRole

class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employeeId: str
    firstName: str
    lastName: str
    email: str | None
    role: EmployeeRole

class EmployeeEmailUpdate(BaseModel):
    email: str

class EmployeeCreateBody(BaseModel):
    firstName: str
    lastName: str
    email: str | None = None
    role: EmployeeRole
