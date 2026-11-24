from sqlalchemy.orm import Session
from sqlalchemy import select
from models.models import Fee

class FeeRepository:
    session:Session

    def __init__(self, session:Session):
        self.session = session

    def getByAccountId(self, accountId:str):
        # oldest first
        return self.session.scalars(
            select(Fee)
            .where(Fee.accountId == accountId)
            .order_by(Fee.chargedAt, Fee.feeId)
        ).all()
