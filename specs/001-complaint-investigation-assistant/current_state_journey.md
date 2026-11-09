# Current-State Journey (As-Is): Complaint Handling Without the Assistant

**Date**: 2026-10-19 | **Feature**: [spec.md](spec.md) | **Personas**: [personas.md](personas.md)

This describes how a complaint is handled **today**, before the assistant. It is the baseline
that the [assisted journey](assisted_journey.md) improves on. The scenario is the synthetic fee
complaint **CMP-2026-00042** (Jordan Lee, $45 NSF fee).

> Durations are **illustrative assumptions** for the exercise, not measured bank data. Replace
> them if the coach provides real figures.

## Journey map

| # | Lifecycle stage | Actor | What happens today | Systems touched | Est. time | Pain points |
|---|---|---|---|---|---|---|
| 1 | Intake | Customer → bank channel | Jordan submits a complaint through online banking. Free-text narrative only. | Web form | n/a | Narrative lacks dates and identifiers. No prompt for missing facts. |
| 2 | Intake | Ops queue | The complaint lands in a shared mailbox or queue and waits to be picked up. | Email / queue | 0.5–2 days | No urgency signal, so high-risk cases wait like everything else. |
| 3 | Triage | Analyst (Sam) | Reads the narrative and picks a category from memory. Decides urgency by judgment. | CRM | 10 min | Inconsistent categories. No rule-based urgency. Ambiguity isn't recorded. |
| 4 | Investigation | Analyst | Looks up the customer, then the account, then the transactions on separate screens. Re-keys IDs. | Core banking, card viewer | 20–30 min | Repetitive lookups. Risk of opening the wrong customer with the same family name. |
| 5 | Investigation | Analyst | Checks complaint history and prior fee reversals by scrolling notes. | CRM notes | 10–15 min | History is unstructured, so prior reversals are easily missed. |
| 6 | Investigation | Analyst | Searches the policy drive for "NSF fee". Finds several versions. | Shared drive | 15–20 min | Outdated versions. No section-level citation. Paraphrasing creeps in. |
| 7 | Investigation | Analyst | Notices that the "same-morning deposit" can't be confirmed. Emails the customer. | Email | 5 min, plus days waiting | Missing information is discovered late. No tracked "needs information" state. |
| 8 | Recommendation | Analyst | Writes the summary and recommendation from scratch in a document. | Word / email | 20–30 min | Facts, policy and opinion are mixed together. No sources. No confidence statement. |
| 9 | Approval | Analyst → Supervisor (Dana) | Emails the summary and asks for approval of the fee reversal. | Email | 1–3 days | Supervisor re-checks systems. Approval sits in an email thread. |
| 10 | Approval | Supervisor | Approves by email reply, or asks questions, which restarts steps 4–8. | Email | 15–30 min | No structured reject or request-changes path. Rework loops. |
| 11 | Response and closure | Analyst | Writes the reply to the customer and updates the status manually. | Email, CRM | 15 min | Status history is incomplete. Audit trail is scattered across mailboxes. |

**Total analyst hands-on time**: about 2 to 2.5 hours. **Elapsed time**: about 3 to 7 business
days.

## Key pain points (US-001 input)

1. **Fragmented information**: facts live in 3 to 4 systems plus unstructured notes, so there is
   repeated manual lookup (steps 4–5).
2. **Unreliable policy use**: no versioned, citable source, so paraphrase is treated as policy
   (step 6).
3. **Late discovery of missing information**: no required-evidence checklist per category
   (step 7).
4. **Mixed evidence types**: summaries blend verified facts, policy and opinion, so reviewers
   re-check everything (steps 8–10).
5. **Weak auditability**: approvals and status changes sit in email and are hard to reconstruct
   (steps 9–11).
6. **No consistent triage**: urgency is set by judgment, so high-risk cases such as Maya Chen's
   $2,750 dispute can wait in the general queue (steps 2–3).

## Emotional curve (analyst)

```text
Confident ── step 3 ──╮
                      ╰─ frustrated (steps 4–6 lookups) ─╮
                                                         ╰─ stuck (step 7 missing info)
                                     anxious (steps 9–10 rework) ─╯
                                                        relieved at closure (step 11)
```

## Moments that matter (targets for the assisted journey)

- Steps 4 to 6: gather all facts and cited policy in one step.
- Step 7: flag missing information immediately, at triage and investigation.
- Step 8: a draft that keeps the four evidence types separate.
- Steps 9 to 10: a structured review with recorded decisions.
- Step 11: an automatic, append-only status and audit history.
