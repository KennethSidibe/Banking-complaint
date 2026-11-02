from datetime import datetime
from pydantic import BaseModel, ConfigDict
from models.Enums import ComplaintCategory, ComplaintPriority, ComplaintStatus, ComplaintChannel

class ComplaintResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    complaintId: str
    customerId: str
    receivedAt: datetime
    channel: ComplaintChannel
    category: ComplaintCategory
    complaintText: str
    priority: ComplaintPriority | None
    status: ComplaintStatus
    assignedAnalystId: str | None

class ComplaintCreateBody(BaseModel):
    customerId: str
    channel: ComplaintChannel
    category: ComplaintCategory
    complaintText: str
    priority: ComplaintPriority | None = None
    assignedAnalystId: str
