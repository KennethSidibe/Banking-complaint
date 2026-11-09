from datetime import datetime
from pydantic import BaseModel, ConfigDict
from models.Enums import ComplaintStatus

class ComplaintStatusHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    historyId: int
    complaintId: str
    oldStatus: ComplaintStatus | None
    newStatus: ComplaintStatus
    changedBy: str | None
    changedAt: datetime | None
    comments: str | None

class ComplaintStatusHistoryCreateBody(BaseModel):
    complaintId: str
    newStatus: ComplaintStatus
    changedBy: str
    comments: str | None = None
