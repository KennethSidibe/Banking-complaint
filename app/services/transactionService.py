from datetime import date
from repositories.transactionRepository import TransactionRepository
from errors import InvalidInputError

class TransactionService:
    transactionRepository:TransactionRepository
    def __init__(self, transactionRepository:TransactionRepository):
        self.transactionRepository = transactionRepository

    def getTransactionsForAccount(self, accountId:str, fromDate:date | None = None, toDate:date | None = None):
        if fromDate is not None and toDate is not None and fromDate > toDate:
            raise InvalidInputError("fromDate is after toDate")
        return self.transactionRepository.getByAccountId(accountId, fromDate, toDate)
