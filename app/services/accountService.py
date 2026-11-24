from repositories.accountRepository import AccountRepository
from errors import AccountNotFoundError

class AccountService:
    accountRepository:AccountRepository
    def __init__(self, accountRepository:AccountRepository):
        self.accountRepository = accountRepository

    def getAccount(self, accountId:str):
        account = self.accountRepository.getById(accountId)
        if account is None:
            raise AccountNotFoundError(f"Account {accountId} not found.")
        return account
