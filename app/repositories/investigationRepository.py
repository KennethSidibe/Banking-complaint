from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy import select
from models.models import Investigation

class InvestigationRepository:
    session:Session

    def __init__(self, session:Session):
        self.session = session

    def getOpenInvestigation(self, complaintId:str, analystId:str):
        # the analyst's investigation on this complaint that isn't completed yet, newest first
        return self.session.scalars(
            select(Investigation)
            .where(Investigation.complaintId == complaintId)
            .where(Investigation.analystId == analystId)
            .where(Investigation.completedAt.is_(None))
            .order_by(Investigation.startedAt.desc(), Investigation.investigationId.desc())
            .limit(1)
        ).first()

    def getLastInvestigationId(self):
        return self.session.scalars(
            select(Investigation.investigationId)
            .order_by(Investigation.investigationId.desc())
            .limit(1)
            ).first()

    def addInvestigation(self, investigationId:str, complaintId:str, analystId:str, summary:str):
        investigation = Investigation(
            investigationId=investigationId,
            complaintId=complaintId,
            analystId=analystId,
            startedAt=datetime.now(),
            investigationSummary=summary
        )
        self.session.add(investigation)
        return investigation

    def commitChanges(self):
        self.session.commit()
