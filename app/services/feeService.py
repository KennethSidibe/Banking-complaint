from repositories.feeRepository import FeeRepository

class FeeService:
    feeRepository:FeeRepository
    def __init__(self, feeRepository:FeeRepository):
        self.feeRepository = feeRepository

    def getFeesForAccount(self, accountId:str):
        # empty list is fine, an account can have no fees
        return self.feeRepository.getByAccountId(accountId)
