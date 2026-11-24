from repositories.policyRepository import PolicyRepository
from errors import PolicyNotFoundError, PolicySectionNotFoundError

# the policy_document and policy_section tables, not the .docx policies the RAG reads
class PolicyService:
    policyRepository:PolicyRepository
    def __init__(self, policyRepository:PolicyRepository):
        self.policyRepository = policyRepository

    def getPolicyDocument(self, policyId:str):
        policy = self.policyRepository.getDocumentById(policyId)
        if policy is None:
            raise PolicyNotFoundError(f"Policy {policyId} not found.")
        return policy

    def getPolicySection(self, sectionId:str):
        section = self.policyRepository.getSectionById(sectionId)
        if section is None:
            raise PolicySectionNotFoundError(f"Policy section {sectionId} not found.")
        return section
