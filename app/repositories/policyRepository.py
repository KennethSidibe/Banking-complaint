from sqlalchemy.orm import Session
from models.models import PolicyDocument, PolicySection

# the policy_document and policy_section tables, not the .docx policies the RAG reads
class PolicyRepository:
    session:Session

    def __init__(self, session:Session):
        self.session = session

    def getDocumentById(self, policyId:str):
        return self.session.get(PolicyDocument, policyId)

    def getSectionById(self, sectionId:str):
        return self.session.get(PolicySection, sectionId)
