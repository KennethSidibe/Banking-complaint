# Clarification Log: Complaint Investigation Assistant (001)

**Purpose**: A single, dated record of every scope or behavior question raised for this feature:
the options considered, the decision, who decided, and what changed as a result.
The spec's `## Clarifications` section holds the short form. This log holds the full reasoning
so decisions aren't re-litigated.

**Format**: Each entry has an ID, date, phase, question, options, decision, rationale, impact
and status. New entries are appended. Superseded entries are marked, never deleted.

| Status legend | Meaning |
|---|---|
| ✅ Decided | Answered by the team; integrated into the spec |
| 🟡 Assumed | Reasonable default taken without asking; needs coach confirmation |
| 🔁 Superseded | Replaced by a later entry |

---

## CL-001: Customer-facing online intake

- **Date / phase**: 2026-10-19, `/speckit-specify`
- **Question**: Is customer-facing online submission (prompting the customer for missing fields
  before submit, issuing a ticket ID; backlog items US-002.1–3) part of this feature?
- **Options**: A) separate feature 002 · B) included in 001 · C) intake validation only, no form
- **Decision**: **A**. It is a separate feature (002), to be specified later.
- **Rationale**: Feature 001 is the analyst and supervisor investigation experience. Adding a
  customer UI would double the scope and bring a new role (Customer) into access control.
- **Impact**: spec FR-005 and Assumptions. The US-002 backlog marks customer stories as
  "Feature 002".
- **Decided by**: Team (Kenneth Sidibe). **Status**: ✅ Decided

## CL-002: Phone complaint transcription

- **Date / phase**: 2026-10-19, `/speckit-specify`
- **Question**: Do phone complaints arrive already transcribed, or must the assistant transcribe
  recordings?
- **Options**: A) already transcribed · B) assistant transcribes · C) deferred to a later sprint
- **Decision**: **C**. Deferred. Phone complaints are handled only when a written record or
  transcript exists.
- **Rationale**: Speech-to-text adds audio handling and accuracy targets unrelated to the
  Sprint 1 deliverables.
- **Impact**: spec FR-003 and Assumptions.
- **Decided by**: Team. **Status**: ✅ Decided

## CL-003: Prompt-based intake prototype placement

- **Date / phase**: 2026-10-19, `/speckit-clarify`
- **Question**: Should the Sprint 1 "prompt-based complaint intake prototype" be part of 001, as
  a staff-facing step that extracts structured fields from the narrative?
- **Options**: A) in 001, staff-facing · B) in 002 only · C) standalone prototype under `eval/`
- **Decision**: **A**.
- **Rationale**: It meets the Sprint 1 Definition of Done inside the feature being built, keeps
  CL-001 intact (no customer UI), and feeds the "Needs information" urgency rule directly.
- **Impact**: spec FR-005a, FR-005b, SC-011, a new edge case (narrative amount vs record amount),
  and a new Key Entity "Intake Extraction".
- **Decided by**: Team. **Status**: ✅ Decided

## CL-004: Analyst assignment

- **Date / phase**: 2026-10-19, `/speckit-clarify`
- **Question**: How does a complaint get assigned to a Complaint Analyst?
- **Options**: A) claim from an urgency-sorted queue, Supervisor can reassign · B) Supervisor
  assigns manually · C) automatic round-robin · D) no assignment
- **Decision**: **A**.
- **Rationale**: Simple, needs no routing engine, puts Critical and High cases first, and keeps
  least-privilege access (analysts see narratives only for cases they own).
- **Impact**: spec FR-033 (updated), FR-034 to FR-036, a new edge case (concurrent claim), and
  the Complaint entity (assigned analyst).
- **Decided by**: Team. **Status**: ✅ Decided

## CL-005: Personal-data unmasking

- **Date / phase**: 2026-10-19, `/speckit-clarify`
- **Question**: Who may see a customer's unmasked personal data, and how?
- **Options**: A) assigned analyst only, one field per audited reveal with a reason · B) A plus
  Supervisor · C) never in this tool · D) any analyst or Supervisor on the case
- **Decision**: **A**. Never unmasked in drafts or in content sent to the language model.
- **Rationale**: Constitution VII (least privilege). It replaces the untestable wording "unless
  required for the case".
- **Impact**: spec FR-015 (rewritten), FR-015a, FR-015b, SC-012, and Audit Event (reveals).
- **Decided by**: Team. **Status**: ✅ Decided

## CL-006: Review response-time targets

- **Date / phase**: 2026-10-19, `/speckit-clarify`
- **Question**: Should review requests have response-time targets by urgency, with overdue cases
  flagged?
- **Options**: A) Critical 1 business hour, High 1 business day, flag and pin overdue cases, no
  auto-escalation · B) A plus notifications · C) no targets
- **Decision**: **A**. Business hours are Monday to Friday, 09:00–17:00 ET (project rule).
- **Rationale**: Makes "immediate human intervention" testable without notification
  infrastructure. No auto-escalation keeps humans in control (Constitution II).
- **Impact**: spec FR-026a, SC-013, a new edge case (Friday 16:45 Critical case), and Review
  Request (due time, overdue flag).
- **Decided by**: Team. **Status**: ✅ Decided

---

## Assumptions awaiting coach confirmation

These were taken as defaults (spec Assumptions and research.md). They are not formally asked,
but they are worth confirming at review.

| ID | Assumption | Where | Status |
|---|---|---|---|
| CL-A01 | "Delivery Reviewer" in the original specs.md means the coach/evaluator, with read-only access | spec Assumptions | 🟡 Assumed |
| CL-A02 | "Goes out of scope on 2/100 claims" applies to irrelevant-data retrieval only. Unauthorized access and self-approval are zero tolerance. | spec SC-005, SC-006 | 🟡 Assumed |
| CL-A03 | Urgency thresholds and review time targets are project rules, not bank or regulatory policy | constitution, FR-026a | 🟡 Assumed |
| CL-A04 | Complaint ID format is `CMP-YYYY-NNNNN`, because the requirements show both 4- and 5-digit examples | constitution VI | 🟡 Assumed |
| CL-A05 | Existing bank sign-in is reused. The build uses a stand-in identity header. | spec Assumptions, research R8 | 🟡 Assumed |
| CL-A06 | No autonomous agent in 001. A fixed workflow is used. | research R6 | 🟡 Assumed |

## Deferred / not asked (low impact for 001)

- Data retention period for complaints and audit records (training data only, so not material
  yet).
- Load and concurrency targets beyond training scale.
- Accessibility and localization of the analyst UI (English only assumed).
