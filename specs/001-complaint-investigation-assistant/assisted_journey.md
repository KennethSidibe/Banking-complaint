# Assisted Journey (To-Be): Complaint Handling With the Assistant

**Date**: 2026-10-19 | **Feature**: [spec.md](spec.md) | **Baseline**: [current_state_journey.md](current_state_journey.md) | **Personas**: [personas.md](personas.md)

This is how the same complaints are handled once the Complaint Investigation Assistant is in
place. The **assistant prepares; humans decide**. Times are targets from the spec's success
criteria or illustrative estimates. Estimates are marked "≈".

## Scenario A: Fee complaint CMP-2026-00042 (Jordan Lee, $45 NSF fee)

| # | Stage | Actor | What happens | Evidence label | Spec ref | Time |
|---|---|---|---|---|---|---|
| 1 | Intake | Bank channel | The complaint is captured with an ID and stored with the narrative unchanged | n/a | FR-001, FR-002 | n/a |
| 2 | Intake | Assistant | **Intake extraction** pulls out: amount "$45", fee type "NSF", requested outcome "reverse fee + explanation", claimed same-morning deposit. Each field quotes its narrative span. No account number is stated, so the field is marked **missing**. | System-generated (extraction) | FR-005a | seconds |
| 3 | Triage | Assistant | Category **Fees** (rule matched). Urgency **Standard** (rule U4: under $500, no indicator). Shown with the rule ID. | System-generated (rule) | FR-016, FR-017 | seconds |
| 4 | Triage | Analyst (Sam) | Sees the case in the **urgency-sorted queue** (ID, category, urgency only) and **claims** it. Claim is audited. | Human decision | FR-034, FR-035 | ≈ 1 min |
| 5 | Investigation | Assistant | Retrieves **verified facts** for this customer only: fee transaction (posted 10:02), scheduled payment (09:30), deposits that day (posted 13:15, *after* the payment), and prior fee reversals in 12 months (1, on 2026-01-12). Each fact shows its source record. | Verified fact | FR-006, FR-007, FR-014 | seconds |
| 6 | Investigation | Assistant | Retrieves **policy evidence**: *Account Fee Guide v3.1, §4.2 NSF fee reversal* (effective 2026-01-01). The relevant section is highlighted. | Retrieved policy evidence | FR-008 to FR-010 | seconds |
| 7 | Investigation | Assistant | **Evidence check**: the narrative says "deposited the same morning", but the record shows a 13:15 posting, so it is marked **contradictory**. The "told previously no fee" claim has no record, so it is **missing**. | Issues panel | FR-011, edge cases | seconds |
| 8 | Recommendation | Assistant | Drafts an **Advisory** recommendation: "§4.2 allows one goodwill reversal per 12 months; one was used on 2026-01-12. Proposed action: *Request more information* (call record of the prior assurance) before any reversal." Includes a **confidence statement** ("Medium: posting times verified; prior-assurance claim unverified"). | System-generated analysis | FR-019 to FR-022 | Workflow total under 2 min (SC-008) |
| 9 | Recommendation | Analyst | Reviews the four labelled sections and the masked data. Reveals the account number once for a call-log lookup, with a reason, which is audited. Accepts the proposed action. The assistant drafts a missing-information request, and Sam edits and sends it through bank channels. | Human decision | FR-015a, FR-022 | ≈ 10 min |
| 10 | Recommendation | Analyst | Customer reply and call log arrive, showing the assurance was given. Sam edits the recommendation to **Propose fee reversal**, which creates version 2 (version 1 kept). It is a sensitive action, so it is **routed to review**. | Human decision | FR-023, FR-024 | ≈ 5 min |
| 11 | Approval | Supervisor (Dana) | Opens the review screen with the four sections, proposed action and confidence statement, and **approves** with a note. The decision is recorded under *Human decisions*. Neither Sam, as the requester, nor the system can approve it. | Human decision | FR-025 to FR-027 | ≈ 5 min |
| 12 | Response and closure | Assistant → Analyst | Drafts the outcome response from the **approved** decision only, with personal data masked. Sam edits, sends, and confirms **sent**. Status becomes **Closed**. | Human decision | FR-029, US6 | ≈ 5 min |
| 13 | Any | Anyone authorized | Opens **history**: every claim, data access, reveal, recommendation version, review decision and status change, with actor and time. It can't be edited. | Audit | FR-030 to FR-032 | n/a |

**Analyst hands-on time**: ≈ 25–30 min (baseline ≈ 2–2.5 h). **Elapsed time**: driven by the
customer's reply, not internal hand-offs.

## Scenario B: Card dispute CMP-2026-00481 (Maya Chen, CAD $2,750 card-not-present)

| # | What is different | Spec ref |
|---|---|---|
| 1 | Intake extraction captures the amount, merchant, "do not recognize" (unauthorized statement) and "card is still with me" (possession) | FR-005a |
| 2 | Urgency **High** (rule U2: ≥ CAD $2,500), so the case goes to the **top of the queue** | FR-017, FR-034 |
| 3 | Proposed action **Escalate fraud** is sensitive, so a review request is created automatically with a **due time of 1 business day** (High). A Critical case would get 1 business hour. | FR-024, FR-026a |
| 4 | If still undecided after the due time, it is flagged **Overdue** and pinned to the top of the Supervisor queue. Nothing auto-escalates. | FR-026a, SC-013 |
| 5 | The assistant never infers intent or liability. Risk flags only quote stated facts. | FR-018 |

## What the assistant will not do (in every scenario)

- Decide or approve any sensitive outcome, or approve on anyone's behalf.
- Contact the customer. It only drafts.
- Show another customer's data, even with the same family name or a mutual complaint.
- Present generated text as policy, or invent a missing value.
- Continue when evidence, policy or a service is unavailable. It flags the case for the analyst
  instead.

## Before and after (moments that matter)

| Moment | Today | With the assistant |
|---|---|---|
| Gathering facts and policy | 45–65 min across 4 systems | Seconds, one screen, every item sourced |
| Missing information | Found late, by email | Flagged at intake and investigation |
| Summary quality | Mixed facts, policy and opinion; no sources | Four labelled sections; citations validated |
| Supervisor review | Email; re-checks systems | Structured screen; decision recorded; due times |
| Audit | Scattered mailboxes | Append-only history per case |
