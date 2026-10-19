# Personas: Complaint Investigation Assistant

**Date**: 2026-10-19 | **Feature**: [spec.md](spec.md)

All personas are fictional, and so is every name, bank and figure in this document. Personas
1–3 are primary users of the assistant. Personas 4–6 are affected by it or interact with its
outputs.

---

## 1. Complaint Analyst: Sam Okafor (primary user)

| | |
|---|---|
| **Role** | Owns complaint investigations end to end, validates evidence and prepares the recommendation |
| **Experience** | 3 years in retail banking operations; knows the products well, less confident with policy wording |
| **Caseload** | About 12 to 18 open complaints at a time, mostly fees and card disputes |
| **Systems used today** | Core banking screens, card transaction viewer, CRM notes, shared policy drive, email |

**Goals**
- Reach a defensible outcome quickly without missing a fact.
- Know exactly which policy section applies and be able to quote it.
- Hand a supervisor a case that doesn't come back for rework.

**Pain points today**
- Re-keys the same customer and account identifiers into 3 to 4 systems per case.
- Searches the policy drive by filename and often finds an outdated version.
- Can't tell quickly whether information is missing or just hard to find.
- Writes the case summary from scratch. Quality varies with workload.

**What success looks like with the assistant**
- Opens a complaint and sees the facts, the cited policy and the missing items on one screen.
- Edits an advisory recommendation instead of writing one.
- Trusts that every fact shown belongs to this customer.

**Must not**
- Approve their own sensitive proposal.
- Send anything to the customer that the assistant drafted without reviewing it.

---

## 2. Supervisor / Reviewer: Dana Whitfield (primary user)

| | |
|---|---|
| **Role** | Reviews escalated or sensitive cases; approves, rejects or returns proposed actions |
| **Experience** | 9 years; formerly an analyst; accountable for fee reversals and compensation decisions |
| **Load** | About 20 to 30 review requests per week, with spikes after outages or fee changes |

**Goals**
- Decide quickly with confidence that the evidence is complete and correctly sourced.
- See at a glance what is verified, what is policy, and what is the system's opinion.
- Leave an audit trail that will stand up to internal audit.

**Pain points today**
- Receives free-text summaries with no sources and has to re-check systems.
- Can't easily tell whether a cited "policy" is real text or the analyst's paraphrase.
- Approvals happen by email, so the decision record is scattered.

**What success looks like**
- A review screen showing the four labelled evidence sections, the proposed action and the
  confidence statement, with Approve, Reject and Request changes buttons and a required reason.

---

## 3. Delivery Reviewer: Coach / Evaluator (secondary user)

| | |
|---|---|
| **Role** | Assesses whether the solution meets the specification and success criteria |
| **Access** | Read-only: cases, audit history, evaluation results |

**Goals**: Verify the success criteria (SC-001 to SC-010) using reproducible evaluation runs.
Inspect individual failures by category. Confirm no real data and no secrets are present.

---

## 4. Customer: Jordan Lee (affected party, not a user)

| | |
|---|---|
| **Context** | Retail chequing customer charged a $45 NSF fee after a scheduled payment |
| **Channel** | Online banking complaint form |

**Goals**: Get the fee reversed, or at least get a clear explanation, without repeating the
story.

**Pain points**: Slow responses, being asked for the same information twice, and inconsistent
answers from different staff.

**Relationship to the assistant**: Never interacts with it directly. Benefits from faster,
consistent and well-explained outcomes. Their personal data is masked in summaries and drafts.

---

## 5. Customer: Maya Chen (affected party, high-urgency scenario)

| | |
|---|---|
| **Context** | Unrecognized CAD $2,750 card-not-present purchase; card still in their possession |
| **Channel** | Mobile app |

**Goals**: Stop further unauthorized use and get the charge investigated urgently.

**Relationship to the assistant**: Their case is triaged High and must go to Supervisor review
and fraud routing. The assistant must not infer intent or liability.

---

## 6. Compliance / Fraud Specialist (escalation destination)

Receives cases escalated by a Supervisor, such as fraud, legal or regulatory matters. This role
is **not simulated as an AI decision-maker**. In this feature it appears only as the target of
an `ESCALATE_FRAUD` or `ESCALATE_SPECIALIST` proposed action.

---

## Persona → user story map

| Persona | Spec user stories |
|---|---|
| Complaint Analyst | US1 summary, US2 triage, US3 recommendation, US5 history, US6 drafts |
| Supervisor | US4 review gate, US5 history |
| Delivery Reviewer | US5 history (read-only), evaluation (SC-001 to SC-010) |
| Customers | Indirect beneficiaries of US1 to US6; drive the edge cases |
