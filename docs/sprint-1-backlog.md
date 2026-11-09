# Sprint 1 Backlog: US-001 and US-002

**Date**: 2026-10-19 · **Source**: "Forward Deployed AI Engineer Sprint 1 Stories and Learning
Plan, Consultant Version" · **Feature spec**:
[specs/001-complaint-investigation-assistant/spec.md](../specs/001-complaint-investigation-assistant/spec.md)

**Priority**: MoSCoW (Must / Should / Could / Won't this sprint). **Size**: story points
(1, 2, 3, 5, 8). **Status**: To do / In progress / Done (draft) / Done (reviewed).

---

## US-001: Understand the business problem

> *As a consultant, I want to understand the complaint-resolution business problem so that I
> can explain the users, pain points, constraints, and success measures.*

**Deliverable**: [business-problem-summary.md](business-problem-summary.md)

| ID | Backlog item | Priority | Size | Status | Output |
|---|---|---|---|---|---|
| US-001.1 | Identify stakeholders and their roles | Must | 2 | Done (draft) | Summary §2; [personas.md](../specs/001-complaint-investigation-assistant/personas.md) |
| US-001.2 | Map the current complaint-resolution workflow end to end | Must | 3 | Done (draft) | [current_state_journey.md](../specs/001-complaint-investigation-assistant/current_state_journey.md) |
| US-001.3 | Document pain points with evidence from the workflow | Must | 2 | Done (draft) | Summary §4 |
| US-001.4 | Document business constraints (human control, privacy, security, audit, scope, time) | Must | 2 | Done (draft) | Summary §5 |
| US-001.5 | Define measurable success metrics with baselines and targets | Must | 3 | Done (draft) | Summary §6; spec SC-001 to SC-013 |
| US-001.6 | Write personas for primary and affected users | Should | 3 | Done (draft) | personas.md |
| US-001.7 | Describe the assisted (to-be) journey | Should | 3 | Done (draft) | [assisted_journey.md](../specs/001-complaint-investigation-assistant/assisted_journey.md) |
| US-001.8 | Review the problem summary with the coach and record feedback | Must | 1 | To do | [clarification_log.md](../specs/001-complaint-investigation-assistant/clarification_log.md) (CL-A01 to CL-A06) |

### US-001 acceptance criteria

- [x] Stakeholders and their roles are identified (at least Analyst, Supervisor, Customer,
      Specialist and Delivery Reviewer).
- [x] At least 3 business pain points are documented, each linked to a workflow step (6
      documented: P1 to P6).
- [x] The current complaint workflow is outlined from intake to closure.
- [x] Constraints cover human control, privacy, security, auditability, scope and time.
- [x] Every success metric has a numeric target and maps to a spec success criterion.
- [ ] The coach has reviewed the summary, and the open assumptions (CL-A01 to CL-A06) are
      confirmed or corrected.

---

## US-002: Define complaint-intake stories

> *As a business analyst, I want to define complaint-intake stories so that the team can
> implement against clear acceptance criteria.*

**Deliverable**: this prioritized intake backlog. Scope follows the clarification log: intake
for **feature 001 is staff-facing** (CL-003). Customer-facing submission belongs to
**feature 002** (CL-001). Phone transcription is **deferred** (CL-002).

### Prioritized intake stories

| ID | User story | Priority | Size | Feature | Spec ref |
|---|---|---|---|---|---|
| US-002.1 | As a Complaint Analyst, I want the complaint narrative kept exactly as received, so that the customer's own words are always available as evidence. | Must | 1 | 001 | FR-002 |
| US-002.2 | As a Complaint Analyst, I want key fields (identifiers, dates, amounts, requested outcome, authorization statement) extracted from the narrative, each with the text it came from, so that I don't re-key information. | Must | 5 | 001 | FR-005a |
| US-002.3 | As a Complaint Analyst, I want missing required fields flagged rather than guessed, so that I can request them before investigating. | Must | 3 | 001 | FR-011, FR-012 |
| US-002.4 | As a Complaint Analyst, I want each complaint categorized against the bank's taxonomy, with uncertainty shown when it's ambiguous, so that it reaches the right investigation path. | Must | 3 | 001 | FR-016 |
| US-002.5 | As a Supervisor, I want urgency assigned by the project rules with the rule shown, so that high-risk complaints are handled first and consistently. | Must | 3 | 001 | FR-017 |
| US-002.6 | As a Complaint Analyst, I want to claim complaints from a queue sorted by urgency, so that the most urgent work is picked up first. | Must | 3 | 001 | FR-034, FR-035 |
| US-002.7 | As a bank administrator, I want complaint data masked by default and visible only to authorized roles, so that customer information stays protected. | Must | 3 | 001 | FR-015, FR-015a, FR-033 |
| US-002.8 | As a Delivery Reviewer, I want the intake extraction tested against a versioned set of example complaints with failure categories, so that its accuracy is proven, not assumed. | Must | 3 | 001 | FR-005b, SC-011 |
| US-002.9 | As a Complaint Analyst, I want complaints distinguished from routine service requests, so that service requests don't enter the complaint workflow. | Should | 2 | 001 | FR-004 |
| US-002.10 | As a Supervisor, I want to reassign a claimed complaint with a reason, so that workload and expertise can be balanced. | Should | 2 | 001 | FR-036 |
| US-002.11 | As a Complaint Analyst, I want a draft missing-information request to send to the customer, so that I can ask for gaps quickly and consistently. | Should | 2 | 001 | FR-022 |
| US-002.12 | As a customer, I want to submit a complaint online. | Won't (Sprint 1) | n/a | 002 | CL-001 |
| US-002.13 | As a customer, I want to be told about missing information before I submit. | Won't (Sprint 1) | n/a | 002 | CL-001 |
| US-002.14 | As a customer, I want a ticket ID to track my complaint. | Won't (Sprint 1) | n/a | 002 | CL-001 |
| US-002.15 | As a Complaint Analyst, I want phone calls transcribed into a narrative. | Won't (Sprint 1) | n/a | Later | CL-002 |

Items US-002.12 to US-002.14 carry over the customer stories from the team's earlier backlog
(`Prev User specs/US-001 and US-002 Backlog.md`, items US-002.1 to US-002.3). The earlier
"categorize incoming complaints" and "securely stored" items are now US-002.4 and US-002.7.

### Acceptance criteria (Given / When / Then)

**US-002.1: Narrative preserved**
- Given a captured complaint, when any user views it, then the original narrative is shown
  character-for-character as received.
- Given any user or process attempts to modify a stored narrative, then the change is refused
  and the attempt is recorded in the audit history.

**US-002.2: Field extraction**
- Given the narrative "I do not recognize a $2,750 online electronics purchase from yesterday.
  My card is still with me.", when extraction runs, then amount = 2,750, unauthorized statement
  = "I do not recognize", card possession = "My card is still with me", and each value shows its
  source text.
- Given a narrative with no account number, when extraction runs, then the account identifier
  is recorded as **missing**, not filled from another source.

**US-002.3: Missing information flagged**
- Given a card-dispute complaint with no amount, when triage runs, then urgency is "Needs
  information" and the missing field is named.
- Given a fee complaint whose claimed deposit has no matching record, when the investigation
  runs, then the deposit is listed as missing or contradictory, not as a verified fact.

**US-002.4: Categorization**
- Given a narrative about an NSF fee, when classified, then the category is Fees and the
  matching rule is shown.
- Given a narrative that spans fees and poor service, when classified, then both candidate
  categories appear with uncertainty, and the case is flagged for human confirmation.

**US-002.5: Urgency**
- Given amounts of CAD $499.99, $500.00, $2,499.99 and $2,500.00 with no other indicators, when
  triaged, then urgency is Standard, Medium, Medium and High respectively.
- Given CAD $1,200 with an explicit unauthorized-use statement, when triaged, then urgency is
  High.
- Given an active account takeover is described, when triaged, then urgency is Critical
  regardless of any missing fields.

**US-002.6: Claim from queue**
- Given unassigned complaints of mixed urgency, when an analyst opens the queue, then Critical
  appears first, then High, Needs information, Medium and Standard, oldest first within each
  level, and no narrative or personal data is shown.
- Given two analysts claim the same complaint at the same time, then exactly one succeeds and
  the other sees "already claimed".

**US-002.7: Secure storage and access**
- Given a stored complaint, when it is shown in any view, then account numbers show only the
  last 4 digits and email and phone are hidden.
- Given an analyst not assigned to the complaint, when they request it, then access is denied
  and the denial is audited.
- Given the assigned analyst reveals one field with a reason, then only that field is shown and
  the reveal is audited.

**US-002.8: Versioned intake evaluation**
- Given the versioned example set v1, when the evaluation runs, then a per-case result and a
  summary are produced, with failures categorized (missed field, wrong value, invented value).
- Then at least 90% of expected fields are correct and 0 values are invented (SC-011).
- Given a change to the example set, then it is saved as a new version and v1 stays unchanged.

**US-002.9: Complaint vs service request**
- Given "Please update my mailing address", when intake runs, then it is labelled a service
  request and does not enter the complaint workflow.

**US-002.10: Reassignment**
- Given a claimed complaint, when a Supervisor reassigns it with a reason, then the new analyst
  owns it, the previous analyst loses access, and the reassignment is audited.

**US-002.11: Missing-information request draft**
- Given a complaint with missing fields, when the analyst asks for a draft, then the draft lists
  exactly the missing items, contains no unmasked personal data, and is not sent automatically.

### US-002 acceptance criteria (story level)

- [x] Intake stories are written in "As a / I want / so that" form, with a role, a capability
      and a benefit.
- [x] Every story has a priority and a size, and Must stories have testable Given/When/Then
      criteria.
- [x] Each story traces to a functional requirement or a clarification entry.
- [x] Out-of-scope intake stories are kept and explicitly marked "Won't (Sprint 1)", with the
      reason.
- [ ] The backlog has been reviewed with the team or coach and is ready for `/speckit-tasks`.

---

## Definition of Done (US-001 and US-002)

- Business problem, stakeholders, pain points, constraints and KPIs documented.
- User stories prioritized and sized, with testable acceptance criteria.
- Every item traceable to the spec or the clarification log.
- Backlog reviewed with the coach and ready for development.
