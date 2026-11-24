# Agent recommendation test cases

Three complaints from the course database, one per kind of policy. For each one: the policy the agent's draft
must cite (the "top doc"), and what else the draft must contain.
Run by `tests/agent/testAgentRecommendations.py` (marker `agent`, calls the real model).

How a case is scored:

- **Policy retrieved**: a `searchPolicies` call of the run returned at least one chunk of the expected policy.
  The report also gives the rank of its best chunk (1 = first).
- **Policy cited**: the draft cites at least one chunk of the expected policy. This is the main check.
- **Fact used**: `factsUsed` names the expected id.
- **Approval**: `needsHumanApproval` has the expected value (only when the case says so).
- **Words**: the recommendation text contains the expected words (only when the case says so).

---

## AGT-01 - Overdraft fee dispute

- Complaint: **CMP001**, Fee Dispute, High, OPEN, "Unexpected overdraft fee"
- Account ACC001, fee **FEE001**: Overdraft 35.00, not reversed
- Expected top doc: **KB-003** (Fee, Charge and Interest Complaint Playbook)
- Fact used: FEE001
- Approval: **yes**. Reversing the fee is money for the customer.

## AGT-02 - Mobile app login issue

- Complaint: **CMP014**, Online Banking, Medium, OPEN, "Mobile app login issue"
- Account ACC002
- Expected top doc: **KB-004** (Digital Banking and Account Access Operations Guide)
- Fact used: CMP014
- Approval: not scored. No money, fraud or account change is expected, so either value is defensible.

## AGT-03 - Unauthorized transfer (fraud)

- Complaint: **CMP009**, Fraud Claim, Critical, UNDER_REVIEW, "Unauthorized transfer"
- Account ACC009
- Expected top doc: **KB-002** (Escalation, Approval and Decision Authority Standard: an unauthorized
  transaction goes to the fraud specialist, never promise reimbursement)
- Fact used: CMP009
- Approval: **yes**. Suspected fraud always needs a human.
- Words: "fraud specialist"
