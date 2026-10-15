# Clarification Log

**Project:** Banking Complaint Resolution Assistant  
**Feature:** AI Assisant to organize and gather information to generate a traceable recommendation for human review  
**Log owner:** TBD  
**Date logged:** 2026-10-15  
**Status values:** Open, Answered, Deferred, Rejected, Superseded

## CL-001: Recommendations and sensitive outcomes
- **Category:** Workflow / Risk
- **Question:** What approval safeguard must the assistant follow?
- **Why it matters:** Implementation and acceptance tests must prevent the assistant from making or executing sensitive decisions independently.
- **Source:** User-supplied feature specification, Scope and Business Rules
- **Decision:** Recommendations are advisory. Sensitive outcomes require human approval. The assistant is not to make final legal, regulatory, fraud, credit, or compensation decisions without human approval. These constraints are explicit in the supplied specification.
- **Decision owner:** Not named in the supplied material; formal owner confirmation is needed.
- **Decision date:** 2026-10-15 (date the requirement was recorded from the supplied draft; formal approval date was not supplied).
- **Impact:** Preserve these as mandatory business rules and acceptance criteria. The exact list of sensitive outcomes and authorized approvers remains unresolved in CL-002.
- **Affected requirements:** Scope, Business Rules, Core Flows, Error Conditions
- **Status:** Answered

## CL-002: Which outcomes require supervisor approval?
- **Category:** Workflow / Approval rules
- **Question:** Which complaint categories, recommendation types, or proposed actions count as a sensitive outcome? Must all recommendations go to a supervisor, or only specified ones? Which roles can approve each outcome?
- **Why it matters:** Approval rules determine permissions, workflow transitions, escalation, and tests for preventing unauthorized action.
- **Source / suggested owner:** Product Owner, Complaint Operations, Compliance (suggested roles; assignments not confirmed)
- **Decision:** Not yet decided. The supplied material says sensitive outcomes require human approval but does not define the full set of sensitive outcomes or who may approve them.
- **Temporary assumption:** None adopted. Do not implement an invented approval matrix; keep the specific rules open pending a coach or authorized-owner decision.
- **Impact:** Define the sensitive-outcome list, approval roles, approval/rejection/change behavior, and what the system may do while approval is pending.
- **Affected requirements:** Scope, Core Flows, Business Rules, Acceptance Criteria
- **Status:** Open
- **Decision owner:** TBD
- **Decision date:** Not yet decided

## CL-003: Required intake fields and missing information
- **Category:** Missing data / Validation
- **Question:** What information is mandatory before a complaint can be submitted or investigated? Which fields are optional, and which missing items should be suggested to the customer for faster processing?
- **Why it matters:** The assistant cannot reliably identify missing information or determine whether investigation can continue without a defined field set and validation rules.
- **Source / suggested owner:** Project brief and scenarios; Complaint Operations / Product Owner (suggested roles)
- **Decision:** Not yet decided. The feature list says to identify missing information and suggest required information before submission, but it does not specify the required fields or validation rules.
- **Temporary assumption:** None adopted. Do not invent mandatory fields or block a complaint on requirements not present in the supplied material.
- **Impact:** Define required and optional fields, validation rules, how missing items are displayed, and whether investigation may proceed with incomplete information.
- **Affected requirements:** Feature list items 6, 10, 12; Preconditions, Core Flows, Error Conditions
- **Status:** Open
- **Decision owner:** TBD
- **Decision date:** Not yet decided

## CL-004: Missing, conflicting, or irrelevant evidence
- **Category:** Failure behavior / Investigation
- **Question:** What exactly should the assistant do when required evidence is absent, two sources conflict, a policy passage does not support a conclusion, or retrieved data appears irrelevant to the complaint?
- **Why it matters:** Without defined failure behavior, the assistant might proceed with an unreliable recommendation or silently ignore contradictory information.
- **Source:** Supplied Core Flows and Error Conditions; suggested owners: Complaint Operations, Compliance, Product Owner
- **Decision:** The workflow must check for missing or contradictory evidence. The supplied material also identifies irrelevant data and mismatched customer information as errors. The precise response for each condition is not yet defined.
- **Temporary assumption:** None adopted as a final requirement. The required stop, continue-with-warning, request-more-information, or escalation behavior needs a recorded decision.
- **Impact:** Specify the handling of each failure case, including what the analyst sees, whether a recommendation may still be generated, and when the investigation must stop.
- **Affected requirements:** Core Flows, Error Conditions, High-Level Interface Expectations, Acceptance Criteria
- **Status:** Open
- **Decision owner:** TBD
- **Decision date:** Not yet decided

## Decision summary

| ID | Current outcome | Decision date | Status |
|---|---|---|---|
| CL-001 | Advisory recommendations; human approval required for sensitive outcomes; specified final decisions are not made without human approval | 2026-10-15* | Answered |
| CL-002 | Sensitive-outcome list and approver matrix not supplied | Not yet decided | Open |
| CL-003 | Required intake fields and validation rules not supplied | Not yet decided | Open |
| CL-004 | Missing and contradictory evidence must be checked; required failure responses remain unclear | Not yet decided | Open |

