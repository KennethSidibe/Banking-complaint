from sqlalchemy.orm import Session
from models.models import Account

class AccountRepository:
    session:Session

    def __init__(self, session:Session):
        self.session = session

    def getById(self, accountId:str):
        return self.session.get(Account, accountId)
