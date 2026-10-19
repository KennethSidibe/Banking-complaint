# Business Problem Summary: Complaint Resolution (US-001 deliverable)

**Date**: 2026-10-19 · **Story**: US-001 · **Status**: Draft for coach review

> *As a consultant, I want to understand the complaint-resolution business problem so that I
> can explain the users, pain points, constraints, and success measures.*

All names, figures and records are synthetic. Baseline times are illustrative estimates for the
exercise, not measured bank data.

## 1. Problem statement

A bank receives customer complaints by phone, branch, web and email. To investigate one, a
Complaint Analyst must combine the customer's narrative with structured records (customer,
account, transactions, complaint history, service requests), find the policy that applies, and
decide what should happen next. That information is spread across several systems and an
unversioned policy drive. Handling is therefore **slow** (about 2 hours of analyst effort and
3 to 7 days elapsed per case), **inconsistent** (category, urgency and summary quality depend
on the analyst), and **hard to audit** (approvals and status changes live in email).

The bank needs a guided assistant that gathers exact facts and cited policy in one place, flags
what is missing, drafts an advisory recommendation, and routes sensitive decisions to a human
Supervisor. Every piece of evidence must be clearly labelled as verified fact, policy, generated
analysis or human decision.

## 2. Users and stakeholders

| Stakeholder | Role in the process | Interest | Detail |
|---|---|---|---|
| Complaint Analyst | Investigates, validates evidence, prepares the recommendation | Speed, completeness, less rework | [personas §1](../specs/001-complaint-investigation-assistant/personas.md) |
| Supervisor / Reviewer | Approves, rejects or returns sensitive proposals | Confidence in evidence, clear audit trail | personas §2 |
| Customer | Raises the complaint; receives the outcome | Fair, fast, consistent answer | personas §4–5 |
| Compliance / Fraud specialist | Escalation destination | Correct routing of fraud, legal and regulatory cases | personas §6 |
| Delivery Reviewer (coach) | Assesses the solution | Measurable, reproducible results | personas §3 |
| Bank operations management | Owns complaint KPIs | Throughput, consistency, audit findings | n/a |

## 3. Current complaint workflow (summary)

Intake (free text) → shared queue (no urgency signal) → manual triage by judgment → lookups
across 3 to 4 systems → policy search on a shared drive → missing information found late and
chased by email → summary written from scratch → approval by email → reply and manual status
update.
Full step-by-step map:
[current_state_journey.md](../specs/001-complaint-investigation-assistant/current_state_journey.md).

## 4. Pain points

| # | Pain point | Effect | Evidence (journey step) |
|---|---|---|---|
| P1 | Information is fragmented across systems and notes | ≈ 45–65 min of lookups per case; risk of opening the wrong customer | Steps 4–5 |
| P2 | No versioned, citable policy source | Outdated or paraphrased policy used as if it were authoritative | Step 6 |
| P3 | Missing information discovered late | Extra customer contact; days added to elapsed time | Step 7 |
| P4 | Facts, policy and opinion mixed in summaries | Supervisors re-check everything; rework loops | Steps 8–10 |
| P5 | Weak audit trail | Decisions can't be reconstructed reliably | Steps 9–11 |
| P6 | Inconsistent triage | High-risk cases (e.g. a $2,750 card dispute) wait in the general queue | Steps 2–3 |

## 5. Constraints

| Type | Constraint | Source |
|---|---|---|
| Human control | No final legal, regulatory, fraud, credit or compensation decision without human approval; no self-approval | Brief; constitution II |
| Evidence integrity | Generated text is never presented as policy; missing values are never invented | Domain guide §7, §10; constitution III, IV |
| Privacy | Synthetic data only; personal data masked by default; least-privilege access | Domain guide §10; constitution I, VII |
| Security | No secrets in the repo; parameterized SQL; role-based access | Domain guide §10 |
| Auditability | Every action, decision and status change recorded and append-only | Domain guide §8; constitution VI |
| Scope | No direct customer contact; customer intake form and phone transcription out of scope for feature 001 | Clarification log CL-001, CL-002 |
| Time | Sprint 1 delivers the specification, schema, seed data, query pack, setup utility, decision matrix and intake prototype | Sprint 1 DoD |
| Performance | Assistant workflow completes in under 2 minutes per case | Team specs.md |

## 6. Success measures

| KPI | Baseline (illustrative) | Target | Spec ref |
|---|---|---|---|
| Analyst hands-on time per case | ≈ 2–2.5 h | ≤ 30 min | Assisted journey |
| Assistant workflow time (open → summary and next action) | n/a | < 2 min for ≥ 95% of cases | SC-008 |
| Category accuracy | Unmeasured | ≥ 95 / 100 | SC-001 |
| Urgency accuracy | Unmeasured, judgment-based | 100% (rule-based) | SC-002 |
| Correct customer facts retrieved | n/a | ≥ 80%; 0 wrong-customer cases | SC-003 |
| Summary accuracy vs reference | n/a | ≥ 80% | SC-004 |
| Policy claims with valid citation | Low; paraphrase common | 100% | SC-007 |
| Sensitive outcomes without recorded Supervisor decision | Unknown (email) | 0 | SC-006 |
| Actions present in audit history | Partial | 100% | SC-009 |
| Intake fields extracted correctly / invented values | n/a | ≥ 90% / 0 | SC-011 |
| Critical/High reviews flagged when overdue | None | 100% | SC-013 |

## 7. How this supports later work

The specification separates **SQL** (exact facts), **RAG** (cited policy), **typed actions**
(case updates, review routing) and **human decisions**. That separation is the contract that
later API, RAG and agent sprints build on. See
[research.md § SQL/RAG decision matrix](../specs/001-complaint-investigation-assistant/research.md).
