from datetime import date, datetime, time, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select
from models.models import Transaction

class TransactionRepository:
    session:Session

    def __init__(self, session:Session):
        self.session = session

    def getByAccountId(self, accountId:str, fromDate:date | None = None, toDate:date | None = None):
        # oldest first, both dates included
        query = select(Transaction).where(Transaction.accountId == accountId)
        if fromDate is not None:
            query = query.where(Transaction.processedAt >= datetime.combine(fromDate, time.min))
        if toDate is not None:
            # before midnight of the next day, so the whole last day is included
            query = query.where(Transaction.processedAt < datetime.combine(toDate + timedelta(days=1), time.min))
        query = query.order_by(Transaction.processedAt, Transaction.transactionId)
        return self.session.scalars(query).all()
