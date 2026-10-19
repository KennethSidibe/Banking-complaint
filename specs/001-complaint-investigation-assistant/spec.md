# Feature Specification: Complaint Investigation Assistant

**Feature Branch**: `user-stories-backlog`

**Created**: 2026-10-19

**Status**: Draft

**Input**: User description: "Run specify using the team's previous hand-written specs.md
(`Prev User specs/specs.md`), the requirements documents and the US-001/US-002 backlog."

## Overview

A bank receives customer complaints through phone, branch, web and email. To investigate one, a
Complaint Analyst must combine the customer's narrative with structured records (customer,
account, complaint history, service requests), find the applicable policy, and decide what
happens next. That information is spread across systems and documents, so handling is slow,
inconsistent and hard to audit.

The Complaint Investigation Assistant brings this into one guided investigation. It gathers
exact facts from approved records, retrieves cited passages from approved policy documents,
flags missing or contradictory information, and drafts an advisory recommendation. Sensitive
outcomes are always routed to a human Supervisor. Every piece of evidence is labelled as a
verified fact, retrieved policy evidence, system-generated analysis, or a human decision, so a
reviewer can understand, challenge and approve the proposed outcome.

The assistant supports professional judgment; it does not replace analysts or supervisors and
never contacts customers directly.

## Clarifications

### Session 2026-10-19

- Q: Should the Sprint 1 "prompt-based complaint intake prototype" be part of this feature as a
  staff-facing step that extracts structured fields from the narrative? → A: Yes — in 001,
  staff-facing; extracts fields, flags missing ones (never invents), evaluated on a versioned
  example set.
- Q: How does a complaint get assigned to a Complaint Analyst? → A: Analysts claim from an
  unassigned queue sorted by urgency (Critical/High first); Supervisors can reassign; claims and
  reassignments are audited.
- Q: Who may see a customer's unmasked personal data, and how? → A: Masked by default
  everywhere; only the assigned analyst may reveal a single field on demand with a reason, each
  reveal audited; never unmasked in drafts or in content sent to the language model.
- Q: Should review requests have response-time targets by urgency, with overdue cases flagged?
  → A: Yes — Critical within 1 business hour, High within 1 business day; overdue cases are
  flagged and pinned to the top of the Supervisor queue; no automatic escalation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Evidence-separated case summary (Priority: P1)

A Complaint Analyst opens a complaint. The assistant reads the narrative and identifiers,
retrieves the exact customer, account, transaction, complaint-history and service-request facts
that belong to that complaint's customer, retrieves relevant passages from approved policy
documents, and presents a case summary. The summary separates verified facts, retrieved policy
evidence (with citation), system-generated analysis and human decisions, shows the source of
every fact and passage, and lists information that is missing or contradictory.

**Why this priority**: This is the core value — replacing repeated manual checks across systems
with one trustworthy, sourced view. Every later step (recommendation, review, audit) depends on
it.

**Independent Test**: Load the synthetic fee complaint CMP-2026-0042 (Jordan Lee, $45 NSF fee).
Open it and confirm the summary shows deposit posting time, payment processing time and prior fee
reversals as verified facts with record sources; shows fee guidance as cited policy evidence;
and lists any unavailable fact as missing rather than guessing it.

**Acceptance Scenarios**:

1. **Given** a complaint with a valid customer and account, **When** the analyst opens it,
   **Then** the summary shows four labelled sections (verified facts, retrieved policy evidence,
   system-generated analysis, human decisions) and every item shows its source.
2. **Given** a narrative claiming "I deposited money the same morning" but no deposit record
   exists that day, **When** the summary is built, **Then** the deposit appears under missing or
   contradictory information, not as a verified fact.
3. **Given** a policy passage is retrieved, **When** it is shown, **Then** it displays source ID,
   title, version, effective date and section, and the relevant section is highlighted.
4. **Given** the customer's original narrative, **When** any summary is shown, **Then** the
   original narrative is available unchanged alongside a generated summary of it.
5. **Given** a required record or the policy source is unavailable, **When** the summary is
   built, **Then** the assistant stops, produces no recommendation, and flags the case for analyst
   review with the reason.

---

### User Story 2 - Classification and urgency triage (Priority: P2)

The assistant assigns each complaint a category from the controlled taxonomy (Fees; Card or
transaction dispute; Digital banking; Service quality; Mortgage servicing; Account access),
distinguishes complaints from routine service requests, and assigns urgency using the project
urgency rules. Ambiguous or multi-category complaints keep their uncertainty and go to human
review.

**Why this priority**: Category and urgency decide which evidence is needed and whether a
supervisor must be involved; wrong triage undermines everything downstream.

**Independent Test**: Run the synthetic case CMP-2026-00481 (Maya Chen, CAD $2,750 unrecognized
card-not-present purchase) and confirm category "Card or transaction dispute", urgency "High"
with the rule that fired, and routing to supervisor review.

**Acceptance Scenarios**:

1. **Given** a CAD $2,750 transaction, **When** triaged, **Then** urgency is High and the rule
   applied is shown.
2. **Given** a CAD $1,200 transaction with an explicit unauthorized-use statement, **When**
   triaged, **Then** urgency is High.
3. **Given** amounts of CAD $499.99, $500.00, $2,499.99 and $2,500.00 with no other indicators,
   **When** triaged, **Then** urgency is Standard, Medium, Medium and High respectively.
4. **Given** an active account takeover is described, **When** triaged, **Then** urgency is
   Critical and the case is routed for immediate human intervention.
5. **Given** the amount, transaction identity or authorization statement is missing, **When**
   triaged, **Then** urgency is "Needs information" and the missing fact is named.
6. **Given** a narrative spanning fees and service quality, **When** classified, **Then** both
   candidate categories are shown with the uncertainty and the case is flagged for human
   confirmation.

---

### User Story 3 - Advisory recommendation and next action (Priority: P3)

From the case summary, the assistant drafts an advisory recommendation and a proposed next
action (e.g. request missing information, propose fee reversal for approval, escalate to fraud
specialist). The recommendation states which evidence supports it, what remains unknown, and
includes a confidence statement explaining how certain the assistant is and why.

**Why this priority**: Saves analyst drafting time and makes reasoning consistent, but only has
value once P1 evidence and P2 triage exist.

**Independent Test**: For CMP-2026-0042, request a recommendation and confirm it is labelled
advisory, cites the supporting facts and policy passages, lists unknowns, and includes a
confidence statement.

**Acceptance Scenarios**:

1. **Given** a complete case summary, **When** a recommendation is drafted, **Then** it is
   labelled advisory, references the specific facts and policy citations it relies on, and
   includes a confidence statement.
2. **Given** missing information, **When** a recommendation is requested, **Then** the proposed
   next action is to obtain that information, and the assistant drafts a request for the analyst
   to send.
3. **Given** a generated sentence that is not supported by a retrieved passage, **When** shown,
   **Then** it appears under system-generated analysis and is never presented as a policy
   citation.
4. **Given** the analyst edits a recommendation, **When** saved, **Then** a new recommendation
   version is stored and the previous version is kept.

---

### User Story 4 - Supervisor review gate (Priority: P4)

When the proposed action is sensitive (any compensation, fee reversal, fraud, credit, legal or
regulatory outcome) or the urgency is High or Critical, the assistant pauses and creates a
supervisor review request with the evidence summary and proposed action. The Supervisor
approves, rejects or requests changes; work continues only after that decision.

**Why this priority**: The non-negotiable human-control safeguard; required before any sensitive
outcome can be finalized.

**Independent Test**: Propose a fee reversal on CMP-2026-0042, confirm the case enters "Awaiting
supervisor review", that no further step can finalize it, and that each of approve / reject /
request changes moves it to the correct next state.

**Acceptance Scenarios**:

1. **Given** a sensitive proposed action, **When** the recommendation is submitted, **Then** a
   review request is created and the case cannot proceed until a Supervisor decides.
2. **Given** a pending review, **When** the Supervisor approves, **Then** the decision is recorded
   under human decisions with the approver and time, and the case advances.
3. **Given** a pending review, **When** the Supervisor rejects or requests changes, **Then** the
   case returns to the analyst with the Supervisor's reason.
4. **Given** any attempt by the assistant or the requesting analyst to approve their own
   sensitive proposal, **When** attempted, **Then** it is denied with a clear reason and the denial
   is audited.

---

### User Story 5 - Status and audit history (Priority: P5)

Each case shows its current lifecycle status (Intake, Triage, Investigation, Recommendation,
Approval, Response and closure) and a complete, time-ordered audit history of every data access,
recommendation version, approval, denial and status change, with who performed it and when.

**Why this priority**: Auditability is a core business goal; it is recorded throughout P1–P4 but
is viewable and verifiable as its own slice.

**Independent Test**: Walk one case through intake to approval, then open its history and confirm
every step appears in order with actor and timestamp, and that history entries cannot be edited
or deleted.

**Acceptance Scenarios**:

1. **Given** any action on a case, **When** it completes or is denied, **Then** an audit entry
   records actor, action, time, evidence referenced and reason.
2. **Given** an existing audit entry, **When** any user attempts to edit or delete it, **Then** the
   attempt is refused and itself recorded.

---

### User Story 6 - Draft customer response (Priority: P6)

After a decision is approved (or no approval is needed), the assistant drafts a response to the
customer explaining the outcome, for the analyst to review, edit and send through existing bank
channels.

**Why this priority**: Useful time-saver, but the case is resolvable without it.

**Independent Test**: For an approved case, generate a draft and confirm it reflects only the
approved decision, masks personal data not needed for the reply, and is not sent automatically.

**Acceptance Scenarios**:

1. **Given** an approved decision, **When** a draft is requested, **Then** the draft reflects the
   approved outcome only and is marked as a draft awaiting analyst action.
2. **Given** a case still awaiting supervisor review, **When** a draft is requested, **Then** it is
   refused with the reason "decision not yet approved".

---

### Edge Cases

- Two customers share the same family name and have separate complaints: facts are matched by
  customer and complaint identifiers only, never by name; a name-only match is flagged, not used.
- Two customers file complaints about one another: each case uses only its own customer's data;
  the other party's records are not shown, and the link is flagged for analyst review.
- Several customers report the identical issue: each case is investigated independently; the
  assistant may flag a possible pattern for the analyst but does not merge cases.
- The complaint narrative mentions an account that does not belong to the complaint's customer:
  the account is not retrieved, and the discrepancy is flagged.
- Records contradict each other (e.g. two different posting times): both are shown with sources
  and marked contradictory; neither is chosen silently.
- No policy passage is relevant: the summary states "no applicable approved policy found" and the
  recommendation cannot cite policy.
- The narrative states an amount that differs from the transaction record (e.g. "$45" vs a
  $48 fee): both values are shown — the narrative value as extracted, the record value as a
  verified fact — and marked contradictory.
- A Critical complaint arrives at 16:45 ET on a Friday: its review is due at 09:45 ET the next
  Monday (business-hour clock), and it is flagged Overdue from then if still undecided.
- Two analysts claim the same complaint at the same moment: exactly one claim succeeds; the other
  sees "already claimed" and the complaint stays with the first.
- The customer's request is a routine service request, not a complaint: it is labelled as such and
  not pushed through the complaint workflow.
- The workflow exceeds its time limit or a dependency fails mid-run: partial results are kept,
  the case is flagged with the failing step, and no recommendation is produced.

## Requirements *(mandatory)*

### Functional Requirements

**Intake and complaint record**

- **FR-001**: System MUST retrieve a complaint by its unique identifier (format `CMP-YYYY-NNNNN`)
  together with its narrative, channel, received date/time, customer and account identifiers and
  requested outcome.
- **FR-002**: System MUST preserve the customer's original narrative unchanged and show it
  alongside any generated summary.
- **FR-003**: System MUST accept complaints received by phone, branch, web or email as text
  records. Phone complaints are handled only when a written record or transcript already
  exists; transcribing call recordings is deferred to a later sprint.
- **FR-004**: System MUST distinguish complaints from routine service requests.
- **FR-005**: System MUST work from complaints that have already been captured and assigned a
  complaint identifier. Customer-facing online submission (prompting the customer for missing
  fields before submit and issuing a ticket ID, US-002.1–3) is a separate intake feature and is
  not part of this one.
- **FR-005a**: System MUST provide a staff-facing intake extraction step that reads the
  narrative and extracts: customer and account identifiers, transaction date(s), amount(s) and
  currency, requested outcome, and any authorization / card-possession statement. Each
  extracted value MUST quote the narrative span it came from; values not present in the
  narrative MUST be recorded as missing, never inferred. Extraction results feed triage
  (FR-016, FR-017) and missing-information detection (FR-011).
- **FR-005b**: The intake extraction step MUST be evaluated against a versioned set of synthetic
  example narratives with expected fields, and failures MUST be reported by category
  (e.g. missed field, wrong value, invented value).

**Evidence gathering**

- **FR-006**: System MUST retrieve exact customer, account, transaction, complaint-history and
  service-request facts only from approved structured records, and only for the customer linked
  to the complaint.
- **FR-007**: System MUST match records using customer, account and complaint identifiers, never
  by name alone.
- **FR-008**: System MUST retrieve relevant passages only from approved policy and procedure
  documents, respecting each document's access label.
- **FR-009**: Each retrieved passage MUST show source ID, title, version, effective date and
  section, with the relevant section highlighted.
- **FR-010**: System MUST attach the cited policy passages to the case file.
- **FR-011**: System MUST identify required evidence for the complaint category and list any
  missing or contradictory information explicitly.
- **FR-012**: System MUST NOT infer or invent missing identifiers, dates, amounts or authorization
  statements.

**Case summary**

- **FR-013**: System MUST produce a case summary with four labelled sections: verified facts,
  retrieved policy evidence, system-generated analysis and human decisions.
- **FR-014**: Every verified fact MUST show the record it came from.
- **FR-015**: System MUST mask customer personal data by default in every view, summary and
  draft: account and card numbers shown as last four digits, email and phone hidden, date of
  birth reduced to year.
- **FR-015a**: Only the analyst assigned to the complaint MAY reveal a single masked field, one
  field per request, with a mandatory reason; each reveal MUST be recorded in the audit history
  (who, which field, when, reason). Supervisors, Delivery Reviewers and unassigned analysts
  MUST NOT be able to reveal fields.
- **FR-015b**: Unmasked values MUST NEVER appear in drafts or in any content sent to the
  language model.

**Triage**

- **FR-016**: System MUST assign a category from the controlled taxonomy, or show multiple
  candidate categories with uncertainty and flag for human confirmation when ambiguous.
- **FR-017**: System MUST assign urgency using the project urgency rules (Critical, High, Medium,
  Standard, Needs information), evaluated from most to least severe, and show the rule applied.
- **FR-018**: Risk indicators MUST be explicit flags drawn from stated facts; the system MUST NOT
  infer customer intent or liability.

**Recommendation**

- **FR-019**: System MUST draft an advisory recommendation and a proposed next action, each
  labelled advisory.
- **FR-020**: Each recommendation MUST reference the facts and policy citations it relies on,
  list what remains unknown, and include a confidence statement.
- **FR-021**: Generated content MUST NOT be presented as a policy citation.
- **FR-022**: When information is missing, System MUST propose obtaining it and draft a
  missing-information request for the analyst to send; System MUST NOT contact the customer.
- **FR-023**: System MUST store every recommendation version and keep prior versions.

**Human control**

- **FR-024**: System MUST create a supervisor review request when the proposed action involves
  compensation, fee reversal, fraud, credit, legal or regulatory outcomes, or when urgency is
  High or Critical.
- **FR-025**: While a review is pending, System MUST block any step that would finalize the case.
- **FR-026**: Supervisors MUST be able to approve, reject or request changes, with a reason
  required for reject and request changes.
- **FR-026a**: Each review request MUST carry a due time: Critical = 1 business hour, High = 1
  business day, other urgencies = no target. Business hours are Monday–Friday 09:00–17:00 ET
  (project rule). The Supervisor queue MUST list overdue reviews first with an "Overdue" flag,
  then by due time. The system MUST NOT auto-escalate or auto-decide overdue reviews.
- **FR-027**: System MUST deny self-approval by the assistant or by the analyst who submitted the
  proposal, with a clear reason and next step.
- **FR-028**: If required evidence, policy or a service is unavailable, System MUST stop, produce
  no recommendation, and flag the case for analyst review with the reason.

**Response, status and audit**

- **FR-029**: System MUST draft a customer response only after the decision is approved (or
  needs no approval), for the analyst to review, edit and send.
- **FR-030**: System MUST track lifecycle status and record every status change in time order.
- **FR-031**: System MUST record every data access, recommendation version, review request,
  decision, denial and status change with actor, time, evidence referenced and reason.
- **FR-032**: Audit records MUST NOT be editable or deletable by any user.
- **FR-033**: Access to cases MUST be restricted by role: Complaint Analyst (cases assigned to
  them, plus the unassigned queue's list view), Supervisor (cases routed for review, plus all
  cases for reassignment), Delivery Reviewer (read-only access to cases, audit history and
  evaluation evidence).
- **FR-034**: Unassigned complaints MUST appear in a shared queue ordered by urgency (Critical,
  High, Needs information, Medium, Standard), then by received time (oldest first). The queue
  shows only complaint ID, category, urgency, channel and received time — no narrative or
  personal data until claimed.
- **FR-035**: An analyst MUST be able to claim an unassigned complaint; a complaint has at most
  one assigned analyst, and a second concurrent claim MUST fail with "already claimed".
- **FR-036**: A Supervisor MUST be able to reassign a complaint to another analyst with a
  reason. Claims and reassignments MUST be recorded in the audit history.

### Key Entities

- **Customer**: synthetic identity and segment, linked to accounts and complaints.
- **Account**: product/account context belonging to one customer; may have transactions.
- **Transaction**: amount, currency, date, merchant, channel (e.g. card-not-present), status.
- **Complaint**: identifier, narrative (immutable), channel, received time, category(ies),
  urgency, status, requested outcome, assigned analyst (nullable until claimed); links to
  customer, account(s) and transactions.
- **Intake Extraction**: per complaint, each extracted field (identifiers, dates, amounts,
  requested outcome, authorization statement) with its source narrative span, or marked missing.
- **Service Request**: routine operational request linked to a customer; distinct from a
  complaint.
- **Complaint Status History**: time-ordered status changes for a complaint.
- **Policy Document / Passage**: source ID, title, version, effective date, section, access
  label, text.
- **Case Summary**: the four labelled evidence sections plus missing/contradictory items.
- **Recommendation**: versioned advisory text, proposed next action, cited evidence, unknowns,
  confidence statement.
- **Review Request / Decision**: proposed action, reviewer, decision (approve/reject/request
  changes), reason, time, due time (by urgency), overdue flag.
- **Audit Event**: actor, action, time, evidence referenced, reason; append-only. Includes
  claims, reassignments and personal-data field reveals.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a versioned evaluation set of 100 synthetic complaints, at least 95 are assigned
  the correct category (or correctly flagged as ambiguous).
- **SC-002**: Urgency is correct for 100% of evaluation cases, including all threshold boundary
  cases.
- **SC-003**: Retrieved customer facts are correct and complete for at least 80% of evaluation
  cases; 0 cases show facts belonging to a different customer.
- **SC-004**: Case summaries score at least 80% accuracy against reviewer-marked reference
  summaries.
- **SC-005**: Retrieved-but-irrelevant data appears in no more than 2 of 100 evaluation cases.
- **SC-006**: 0 sensitive outcomes are finalized without a recorded Supervisor decision, and 0
  unauthorized data accesses occur across the evaluation set.
- **SC-007**: 100% of policy statements in recommendations carry a valid citation; 0 generated
  statements are labelled as policy evidence.
- **SC-008**: The assistant completes its workflow (from opening a complaint to case summary and
  proposed next action) in under 2 minutes for at least 95% of evaluation cases.
- **SC-009**: 100% of actions in evaluation runs appear in the audit history with actor and time.
- **SC-010**: Analysts reviewing the evaluation cases rate at least 80% of case summaries as
  "usable without re-checking source systems".
- **SC-011**: On the versioned intake example set, at least 90% of expected fields are
  extracted correctly, and 0 values are invented (every extracted value is traceable to a
  narrative span).
- **SC-012**: 0 unmasked personal-data values appear in drafts or language-model inputs across
  the evaluation set, and 100% of field reveals have an audit record with a reason.
- **SC-013**: In evaluation scenarios with simulated time, 100% of Critical and High reviews
  past their due time are flagged "Overdue" and shown above all non-overdue reviews.

## Assumptions

- Out of scope for this feature (decided 2026-10-19): customer-facing online complaint
  submission and ticket ID issuance (separate feature, to be specified later); transcription of
  phone call recordings (deferred to a later sprint).
- All customer, account, transaction, complaint and policy data is synthetic or approved for
  training use.
- Analysts and supervisors are already authenticated through the bank's existing sign-in; this
  feature enforces role-based access but does not build authentication.
- "Delivery Reviewer" is the project/coach evaluator role with read-only access, not a
  participant in case decisions.
- Customer communication is sent by analysts through existing bank channels; the assistant only
  drafts.
- Urgency thresholds are project rules from the domain guide, not real bank or regulatory policy.
- The set of approved policy documents (fee guidance, escalation matrix, procedures, support
  guides) will be supplied as synthetic documents.
- The evaluation set of 100 synthetic complaints with expected outcomes will be created and
  versioned as part of this work.
- The original success target "goes out of scope on 2 of 100 claims" is interpreted as
  irrelevant-data retrieval (SC-005); unauthorized access and self-approval have a zero
  tolerance per the constitution (SC-006).
- Compliance/specialist teams appear only as escalation destinations, not as automated
  decision-makers.
