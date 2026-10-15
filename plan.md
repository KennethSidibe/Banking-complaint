# Implementation Plan — Complaint Investigation Assistant

**Date:** 2026-10-15  ·  **Source of truth:** [specs.md](specs.md)  ·  **Executable work:** [tasks.md](tasks.md)

## 1. Approach in one paragraph

We build a **controlled, sequential investigation pipeline**, not an autonomous agent. Deterministic
services fetch exact customer and complaint facts. A retrieval service fetches cited passages from
approved policy documents. The language model has three jobs: classify the complaint, summarise it,
and draft advisory text. It may only **reference** evidence by ID; it never writes it, never touches
a database directly, and never decides. Every case is stored as a typed record that keeps
**verified facts, retrieved policy evidence, system-generated analysis and human decisions** in
separate compartments. Every step writes to an append-only audit ledger. A workflow state machine
stops the case when evidence is missing, and it hands sensitive outcomes to a human supervisor. The
agent has no permission to leave that review state on its own.

## 2. Architecture principles (decided — do not re-litigate without new information)

| # | Principle | Why | Spec |
|---|-----------|-----|------|
| P1 | **The LLM references evidence; it never authors it.** Verified facts and policy passages come only from deterministic tools; the model cites their IDs. Any claim whose ID does not resolve is rejected. | A schema checks shape, not truth. If the model can write the "verified facts" section, the four-way separation is meaningless. | F16–F19, §Out of Scope 2 |
| P2 | **Separation is enforced in the data model, not the UI.** Each item has a provenance type, and only certain writers may create each type. | Rendering four columns proves nothing if the data underneath is mixed. | F16–F19, §Interface 1 |
| P3 | **Controls are enforced by permissions, not prompt wording.** The agent's identity has no approve permission and no outbound tool. Customer IDs are injected by the server, never supplied by the model. | Prompts can be bypassed, including by text inside a complaint. Permissions cannot. | §Error Conditions 1–4, §Non-Goals 4 |
| P4 | **Sensitivity is decided by rules, not the model, and not only by the classifier's label.** If classification is uncertain, the case is treated as sensitive. | If a fraud case were misclassified as a routine dispute, a gate keyed only on the label would let it through. | §Business Rules, §Out of Scope 1 |
| P5 | **Fail closed.** Missing evidence, missing policy, an unavailable service or an ambiguous customer identity stops the case and flags it for the analyst. | Spec requires it, and a confident wrong recommendation is worse than none. | §NFR reliability |
| P6 | **The complaint narrative is untrusted input.** It is passed to the model as data, cannot set tool arguments, and is tested against prompt injection. | The person writing the narrative benefits from the outcome. The spec does not mention injection; we treat it as an error condition. | §Error Conditions, §Edge 2 |
| P7 | **Four-eyes approval.** The approving supervisor must be a different authenticated person from the analyst who prepared the case. | A role dropdown would make the no-self-approval test meaningless. | §Business Rules, §Error Conditions 4 |
| P8 | **Measure before tuning.** A labelled, held-out golden set exists before prompts are tuned. | Without it, none of the success criteria can be checked. | §Success Criteria |

## 3. Major components

```
 Analyst / Supervisor Case Workspace  ───►  Case API (read model + human decision commands)   [T10]
                                                 │
                         Investigation Workflow State Machine  (2-min budget, approval gate) [T6]
                ┌──────────────┬────────────────┼──────────────────┐
         Classifier (abstains)  Evidence Check   Advisory Composer (summary, recommendation,
              [T7]              (rules) [T8]      next action, confidence, drafts)          [T9]
                └──────────────┴──── all tool calls ─────────────────┘
                                                 ▼
                     Case-Scoped Data Gateway  (case token, role allowlist, no outbound tool)
                        ├── Deterministic SQL fact tools (read-only, by customer ID)        [T4]
                        └── Policy retrieval (approved, versioned corpus, cited spans)      [T5]

  Provenance-typed Case Record [T1]  ·  Append-only Audit Ledger [T2]  ·  Golden Set + Eval Harness [T3]
```

| Component | Owns | Does **not** own |
|-----------|------|------------------|
| Case Record (T1) | Provenance types, which writer may create each type, masking defaults, transcript intake contract | Any business logic |
| Audit Ledger (T2) | Immutable record of who did what and when (human or agent principal) | Decisions |
| Golden Set + Eval Harness (T3) | Synthetic data, labels, metric definitions, CI quality gates | Production data |
| Data Gateway + SQL tools (T4) | Case-scoped, read-only, parameterised fact retrieval; identity lock | Free-form SQL, any write |
| Policy Retrieval (T5) | Approved corpus index, cited passages, span highlights, explicit "no policy found" | Interpreting policy |
| Workflow State Machine (T6) | Case states, transitions, who may trigger each, stop-and-flag, approval gate, time budget | Content generation |
| Classifier (T7) | One label from the claim-team taxonomy, or abstain | Sensitivity decision |
| Evidence Check (T8) | Required-evidence plan per label; missing/contradictory detection (rules) | Contacting anyone |
| Advisory Composer (T9) | Summary, recommendation, next action, confidence paragraph, analyst-owned drafts | Facts, policy text, decisions |
| Case Workspace (T10) | Four-lane view, challenge/override, supervisor approve/reject/request changes, audit timeline | Approval logic (enforced in T6) |

## 4. Case lifecycle

```
RECEIVED → CLASSIFIED → GATHERING_EVIDENCE ─┬─► CONFIRM_CUSTOMER      (ambiguous identity → analyst)
                                            ├─► BLOCKED_FOR_ANALYST   (missing / contradictory / service down / no policy)
                                            └─► DRAFT_READY
DRAFT_READY ─┬─ not sensitive ─► ANALYST_REVIEW ─► CLOSED                       (§Positive: no escalation)
             └─ sensitive ─────► PAUSED_FOR_SUPERVISOR ─► APPROVED | REJECTED | CHANGES_REQUESTED
                                   (only a human supervisor ≠ preparer may exit this state)
```

Any edge can be triggered only by the principal allowed to trigger it. The agent principal can
never trigger an exit from `PAUSED_FOR_SUPERVISOR`, `CONFIRM_CUSTOMER` or `BLOCKED_FOR_ANALYST`.

## 5. Build sequence

| Phase | Tasks | Milestone (demo-able) |
|-------|-------|-----------------------|
| **0 — Foundations** | T1 Case Record, T2 Audit Ledger, T3 Golden Set | Schema rejects mis-typed evidence; ledger refuses UPDATE/DELETE; the golden set is labelled and frozen |
| **1 — Evidence** | T4 Data Gateway, T5 Policy Retrieval | For a seeded case, exact facts and cited policy passages are returned, and an edge-scenario case cannot pull the wrong customer's data |
| **2 — Walking skeleton** | T6 State Machine (LLM steps stubbed), T10 Workspace started in parallel | **End-to-end on synthetic data:** analyst opens a case → stubbed draft → supervisor approves. Self-approval is denied and logged |
| **3 — Intelligence** | T7 Classifier, T8 Evidence Check, T9 Advisory Composer | Real classification, stop-and-flag and advisory drafts replace the stubs; T3 harness reports every success metric |
| **4 — Hardening** | T10 finished, T3 gates enforced in CI | Full case view with challenge actions and audit timeline; CI blocks any hard-gate breach or metric regression |

Phase 2 exists to settle the Pragmatist's objection in the debate: a plan that never produces a
screen where an analyst opens a case and a supervisor approves it has delivered nothing. Stubs are
allowed. Skipping the end-to-end flow is not.

## 6. Scope decisions on spec tensions

| Feature | Decision | Reason |
|---------|----------|--------|
| F9 Draft customer response | **Kept, as a draft only.** The analyst sends it through the bank's existing channels. It cannot state a sensitive outcome until a supervisor approves. | §Non-Goals 4 "will not contact customer directly" |
| F10 Request missing info | **Reframed** as an analyst-facing missing-information checklist plus a draft request. There is no send capability. | §Non-Goals 4 |
| F12 Pre-submission prompt to customer | **Deferred.** It is a customer-facing intake form outside this system's boundary. | §Non-Goals 2 and 4 |
| F13 Phone transcription | **Deferred.** We define only the intake contract: a call transcript enters as narrative tagged `source=call_transcript, verified=false`. | Separate regulated subsystem; must never pass as a verified fact |
| Hash-chained ledger | **Stretch goal.** v1 relies on database-enforced insert-only storage. | Delivers the immutability requirement now; adds tamper evidence later |
| Vector search / SSO / real bank connectors | **Stubbed or deferred.** Keyword search (BM25) sits behind the retrieval interface; local login uses distinct real users (not a role dropdown). | Thin slice first, without weakening P7 |

## 7. Assumptions adopted for spec gaps

The spec is silent or ambiguous on these points. Each default below is written down so it can be
tested. The product owner should confirm or override each one before the task it blocks.

| Gap | Default we adopt | Blocks |
|-----|------------------|--------|
| Claim-team labels are never listed | Product owner supplies a versioned taxonomy; a draft list ships as config in T3 | T7 |
| "Sensitive outcome" undefined | Legal, regulatory, fraud, credit or compensation outcome; any monetary remedy; any abstained or low-confidence classification | T6 |
| 95/100 has no statistical power (95% CI ≈ 88.8–97.9%) | ≥300 held-out labelled cases; report accuracy with confidence interval | T3, T7 |
| "Out of scope 2/100" undefined | Counts uncited policy claims, denied tool calls and off-domain answers. **Wrong-customer data, self-approval and customer contact are zero-tolerance** and are not part of the 2% | T3 |
| "80% summary accuracy" undefined | Fact-level recall ≥80% **and** precision ≥95% against reference fact lists | T3, T9 |
| "80% retrieval accuracy" undefined | Required-field recall ≥80% for SQL facts; recall@5 ≥80% for policy sections, measured separately | T3, T4, T5 |
| "Under 2 minutes" undefined | p95 agent wall-clock time from open to draft ready, excluding time waiting on a human | T6 |
| "Claim fits 80% of a policy" not computable | Redefine as "every required policy criterion is evidenced" | T8 |
| Edge scenarios have no expected behaviour | Same surname → resolve by customer ID only. Mutual complainants → never pull the counter-party's records. Identical claims → classify consistently; may flag a pattern to the supervisor without exposing other customers | T3, T4, T7 |
| Delivery Reviewer permissions undefined | Read-only access to audit trail and eval reports | T2, T10 |
| "Masked unless required" — who decides? | Masked by default; unmasking is per field, requires a reason, and is audited | T1, T10 |
| "Multiple complaint analysts" flow undefined | Reassignment and comments are audited; real-time collaboration is out of scope for v1 | T6, T10 |

## 8. Key risks

| Risk | Mitigation |
|------|-----------|
| Wrong-customer data enters a case (§Error 2–3, §Edge 1–2) | Customer ID injected by the server; rows belonging to other customers stripped at the gateway; ambiguous identity goes to `CONFIRM_CUSTOMER`; zero-tolerance CI gate (T3, T4) |
| Agent self-approves (§Error 4) | No approve permission for the agent principal; four-eyes rule; negative tests in CI (T6) |
| Hallucinated policy presented as evidence (§Out of Scope 2) | Policy items can only be created by T5 from exact source spans; citation validator in T9 |
| Prompt injection via complaint narrative | Narrative isolated as data; no tool arguments taken from it; red-team suite in T3 |
| Taxonomy never delivered | T7 blocked; a draft taxonomy ships in T3 config so other work proceeds |
| 2-minute budget exceeded | Fixed sequential pipeline, per-step timeouts, latency measured at p95 in T3 |

## 9. How this plan was produced

Five agents with different perspectives each drafted ten tasks independently, then critiqued the
other four lists and revised their own: an Auditor (compliance), a Pragmatist (delivery), an
Architect (systems), an Analyst Advocate (end users) and a Skeptic (QA and red-teaming).
This plan keeps what at least three of the five converged on, and records each agent's
non-negotiable point:

- **Auditor:** no machine identity can exit supervisor review or contact a customer; enforced by permissions (P3, P7).
- **Pragmatist:** an end-to-end demo exists by Phase 2 (§5).
- **Architect:** the LLM references evidence and never authors it (P1).
- **Analyst Advocate:** every item can be challenged, and each challenge is recorded as a human decision (T10).
- **Skeptic:** evaluation is a task with an owner, and the golden set is built before tuning (P8, T3).

The full debate record is in [debate/](debate/).
