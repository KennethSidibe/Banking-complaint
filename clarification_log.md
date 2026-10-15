# Clarification Log

This file records each place where the spec was unclear or contradicted itself, what we decided, and how specs.md was changed.

Date of all entries: 2026-10-15
Status of all entries: applied to specs.md, waiting for product owner sign-off.


## C1 — Contacting the customer (F10, F12)

- Issue: F10 says the assistant requests missing information from the customer, and F12 says it prompts the customer before they submit. The Non-Goals say the assistant will not contact the customer directly.
- Decision: The Non-Goal wins. For F10, the assistant drafts the request and the analyst sends it through the bank's existing channels. F12 is removed from current scope because it needs a customer-facing form.
- Spec change: F10 reworded. F12 marked out of current scope.


## C2 — Phone call transcription (F13)

- Issue: Transcription is a separate system with its own accuracy problems. The spec gives no rules for it.
- Decision: Deferred. For now, phone complaints arrive as text. A call transcript is treated as the customer's account of events, not as a verified fact.
- Spec change: F13 marked deferred.


## C3 — What counts as a "sensitive outcome" (Business Rules)

- Issue: The Business Rules require human approval for sensitive outcomes but never say what a sensitive outcome is.
- Decision: A sensitive outcome is any legal, regulatory, fraud, credit or compensation outcome (taken from Out of Scope). Any complaint the agent cannot classify with confidence is also treated as sensitive.
- Spec change: Definition added to Business Rules.


## C4 — Who may approve (Business Rules, Error Conditions)

- Issue: The spec stops the agent from approving its own decision, but it does not say whether the analyst who prepared a case may approve it.
- Decision: The supervisor who approves a sensitive outcome must be a different person from the analyst who prepared the case.
- Spec change: Rule added to Business Rules.


## C5 — Customers who could be confused (Edge Scenarios)

- Issue: The Edge Scenarios describe what can go wrong (same family name, clients complaining about each other, identical complaints) but not what the agent should do.
- Decision: The agent identifies customers by ID only, never by name. If the customer is not certain, the agent stops and asks the analyst to confirm. In a complaint about another client, the agent never retrieves that other client's records.
- Spec change: Expected behavior added under Edge Scenarios.


## C6 — Analyst can challenge the output (Interface Expectations)

- Issue: The problem statement says a reviewer must be able to "understand, challenge and approve" the outcome. The Interface Expectations only cover supervisor approval.
- Decision: The analyst can challenge any item in the case summary. Each challenge is recorded as a human decision.
- Spec change: Bullet added to Interface Expectations.


## C7 — Instructions hidden in the complaint text (Error Conditions)

- Issue: The complaint narrative is written by the customer, who has an interest in the outcome. The spec does not say what happens if the narrative contains instructions to the agent.
- Decision: The narrative is treated as information only. The agent never follows instructions written inside it.
- Spec change: New error condition added.


## C8 — What the 2-minute limit covers (Non-Functional Requirements)

- Issue: The spec does not say whether time spent waiting for a supervisor or analyst counts toward the 2 minutes.
- Decision: The 2 minutes cover the agent's own work only. Time waiting for a human is not counted.
- Spec change: Note added to the 2-minute requirement.


## Open questions (no spec change yet)

- Q1: The claim team labels used for classification (F4) are not listed. The product owner needs to provide them.
- Q2: The Delivery Reviewer is listed as an actor, but the spec gives them no tasks. The journeys do not assign them any behavior.
- Q3: The Success Criteria (95/100, 80% accuracy) do not say how they are measured. Definitions are proposed in plan.md section 7.
