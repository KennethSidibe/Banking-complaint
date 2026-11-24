from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy import select
from models.models import AuditLog

class AuditLogRepository:
    session:Session

    def __init__(self, session:Session):
        self.session = session

    def getAuditLogById(self, auditId:int):
        return self.session.get(AuditLog, auditId)

    def getForEntity(self, entityName:str, entityId:str):
        # oldest first
        return self.session.scalars(
            select(AuditLog)
            .where(AuditLog.entityName == entityName)
            .where(AuditLog.entityId == entityId)
            .order_by(AuditLog.eventTimestamp, AuditLog.auditId)
        ).all()

    def addAuditLog(self, entityName:str, entityId:str, actionType:str, performedBy:str | None, details:str):
        auditLog = AuditLog(
            entityName=entityName,
            entityId=entityId,
            actionType=actionType,
            performedBy=performedBy,
            eventTimestamp=datetime.now(),
            details=details
        )
        self.session.add(auditLog)
        return auditLog

    def commitChanges(self):
        self.session.commit()
