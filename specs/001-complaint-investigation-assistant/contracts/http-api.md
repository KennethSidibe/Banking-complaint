# HTTP API Contract

Base path `/api/v1`. JSON request and response bodies. Every request needs the `X-User-Id`
header. The stand-in identity is resolved to a role (research R8).

**Errors** use one shape:
`{"error": {"code": "...", "message": "...", "next_step": "..."}}`.

| Code | HTTP | When |
|---|---|---|
| `UNAUTHENTICATED` | 401 | Missing or unknown `X-User-Id` |
| `FORBIDDEN` | 403 | Role or assignment not allowed (audited as `ACCESS_DENIED`) |
| `NOT_FOUND` | 404 | Unknown ID, or an ID outside the caller's scope (no existence leak) |
| `INVALID_STATE` | 409 | Transition not allowed from the current status |
| `SELF_APPROVAL_DENIED` | 409 | Decider equals requester, or the actor is not a Supervisor |
| `ALREADY_CLAIMED` | 409 | Claim attempted on a complaint that already has an assigned analyst |
| `DEPENDENCY_UNAVAILABLE` | 503 | DB, retrieval or LLM unavailable. The case is moved to `FLAGGED_FOR_ANALYST`. |
| `VALIDATION_ERROR` | 422 | Bad request body |

**Role legend**: A = Analyst (assigned cases, plus the unassigned queue list), S = Supervisor
(cases with a review request; any case for reassignment), R = Delivery Reviewer (read-only, all
cases).

Complaints are **captured outside this API**. The seed data and `complaints intake ingest`
(see [cli.md](cli.md)) create them, and intake extraction plus triage run immediately as
`SYSTEM`.

## Queue and assignment (CL-004)

### `GET /queue` (A, S)
Lists unassigned complaints in urgency order (see
[data-model.md § Derived queue views](../data-model.md)):
`[{complaint_id, category, urgency, channel, received_at}]`. The response never contains a
narrative or personal data.

### `POST /complaints/{complaint_id}/claim` (A)
Returns `200 {complaint_id, assigned_analyst_id, claimed_at}`, or `409 ALREADY_CLAIMED`. Both
outcomes are audited (`CLAIMED` / `CLAIM_REJECTED`).

### `POST /complaints/{complaint_id}/reassign` (S)
Body: `{"to_analyst_id": "USR-0003", "reason": "..."}`. `reason` is required. Returns `200` with
the new assignment and writes the `REASSIGNED` audit event. The previous analyst gets `404` on
their next request.

## Complaints

### `GET /complaints?status=&urgency=` (A, S, R)
Lists the complaints visible to the caller:
`[{complaint_id, status, category, urgency, received_at, assigned_analyst_id}]`.

### `GET /complaints/{complaint_id}` (A, S, R)
Returns the complaint record: original narrative (unchanged), channel, received_at,
requested_outcome, kind, status, and triage fields. Audited as `DATA_ACCESS`.

### `GET /complaints/{complaint_id}/intake` (A, S, R)
Returns the current intake extraction run (CL-003):
```json
{"run_id": "EXR-00042", "fields": [
  {"field": "AMOUNT", "status": "EXTRACTED", "value": "45.00", "method": "RULE",
   "span": {"start": 25, "end": 28, "text": "$45"}},
  {"field": "ACCOUNT_REF", "status": "MISSING", "value": null, "method": "RULE", "span": null}
]}
```

### `POST /complaints/{complaint_id}/reveal` (A, assigned analyst only; CL-005)
Body: `{"field": "account_number" | "card_number" | "email" | "phone" | "birth_date", "reason":
"..."}`. The reason must be at least 10 characters. Returns
`{"field": "...", "value": "<unmasked>"}` with `Cache-Control: no-store`, and writes the
`FIELD_REVEALED` audit event (field and reason only). Any other caller gets `403` or `404`,
audited as `ACCESS_DENIED`.

## Investigation

### `POST /complaints/{complaint_id}/investigate` (A, assigned analyst only)
Runs the workflow: facts, policy retrieval, evidence check (including intake fields marked
`MISSING`), summary, then recommendation and routing. Triage has already run at capture. It is
idempotent per status: from `TRIAGED`, `NEEDS_INFORMATION` or `FLAGGED_FOR_ANALYST` it runs,
and from any other status it returns `INVALID_STATE`.

Response `200`:
```json
{
  "complaint_id": "CMP-2026-00042",
  "status": "AWAITING_REVIEW",
  "summary": { "...": "CaseSummary — see below" },
  "recommendation": { "...": "Recommendation — see below, or null if halted" },
  "review_id": "REV-00007",
  "halted_reason": null,
  "timings_ms": {"triage": 4, "facts": 12, "retrieval": 9, "llm": 21430}
}
```
When a required dependency or fact is missing, it returns `200` with `status` set to
`NEEDS_INFORMATION` or `FLAGGED_FOR_ANALYST`, `recommendation: null` and `halted_reason` set.
This is not an error, because the workflow behaved correctly (FR-028).

### `GET /complaints/{complaint_id}/summary` (A, S, R)
Returns the latest `CaseSummary`:
```json
{
  "complaint_id": "CMP-2026-00042",
  "original_narrative": "I was charged a $45 non-sufficient funds fee ...",
  "triage": {"category": "FEES", "candidates": [{"category": "FEES", "confidence": 1.0}],
             "urgency": "STANDARD", "urgency_rule": "U4", "needs_human_confirmation": false},
  "verified_facts": [
    {"fact_id": "transaction:TXN-000311:posted_at", "label": "NSF fee posted",
     "value": "2026-03-04T10:02:00-05:00", "source_table": "transaction", "source_id": "TXN-000311"}
  ],
  "policy_evidence": [
    {"chunk_id": "POL-FEE-001#nsf-fee-reversal", "doc_id": "POL-FEE-001", "title": "Account Fee Guide",
     "version": "3.1", "effective_date": "2026-01-01", "section": "4.2 NSF fee reversal",
     "excerpt": "...", "highlight_spans": [[120, 188]]}
  ],
  "generated_analysis": {"label": "System-generated", "text": "...",
                         "cited_fact_ids": ["..."], "cited_chunk_ids": ["..."]},
  "human_decisions": [],
  "issues": [{"kind": "MISSING", "description": "No deposit posted on 2026-03-04 found", "related_ids": []}]
}
```

## Recommendations

### `GET /complaints/{complaint_id}/recommendations` (A, S, R)
Returns all versions, newest first.

### `POST /complaints/{complaint_id}/recommendations` (A)
The analyst creates a new version (an edit). Body:
`{proposed_action, body, cited_fact_ids, cited_chunk_ids, unknowns, confidence_statement}`.
Cited IDs must exist in the current evidence bundle, otherwise the call returns `422`. The
previous version is kept. If the action is sensitive, the case returns to the review-routing
check.

Recommendation shape:
`{recommendation_id, version, label: "Advisory", proposed_action, is_sensitive, body,
cited_fact_ids, cited_chunk_ids, unknowns, confidence_statement, authored_by, created_at}`.

## Reviews

### `POST /complaints/{complaint_id}/reviews` (A)
Submits the latest recommendation for review. The system also creates reviews automatically
when routing requires one. Returns `{review_id, status: "AWAITING_REVIEW", due_at}`, where
`due_at` is `null` unless urgency is CRITICAL or HIGH.

### `GET /reviews?decision=pending` (S, R)
Returns the review queue (CL-006), with overdue reviews first and then by `due_at`:
`[{review_id, complaint_id, urgency_at_request, requested_at, due_at, is_overdue,
proposed_action}]`. `is_overdue` is computed when the request is made. Nothing is escalated
automatically.

### `POST /reviews/{review_id}/decision` (S)
Body: `{"decision": "APPROVED" | "REJECTED" | "CHANGES_REQUESTED", "reason": "..."}`.
`reason` is required unless the decision is `APPROVED`. Returns `SELF_APPROVAL_DENIED` if the
caller requested the review. Returns `{review_id, decision, decided_by, decided_at,
complaint_status}`.

## Drafts

### `POST /complaints/{complaint_id}/drafts` (A)
Body: `{"kind": "MISSING_INFO_REQUEST" | "OUTCOME_RESPONSE"}`. For `OUTCOME_RESPONSE`, it returns
`INVALID_STATE` with message "decision not yet approved" unless the status is `APPROVED` or
`READY_FOR_RESPONSE`. Returns `{draft_id, kind, body, status: "DRAFT_AWAITING_ANALYST"}`. The
system never sends a draft.

### `POST /complaints/{complaint_id}/close` (A)
Body: `{"response_sent_confirmation": true}`. Allowed only from `RESPONSE_DRAFTED`.

## Audit

### `GET /complaints/{complaint_id}/history` (A, S, R)
Returns `{status_history: [...], audit_events: [...]}` in time order.

### `PUT` / `PATCH` / `DELETE /audit/*` (any role)
Always returns `405`. The attempt is recorded as `AUDIT_EDIT_REFUSED`.

## HTML pages (same auth, rendered views over the endpoints above)

- `GET /ui/queue`: the unassigned queue with a Claim button for analysts.
- `GET /ui/reviews`: the Supervisor review queue with an "Overdue" badge.

- `GET /ui/complaints/{id}`: the analyst case view. It shows four visually distinct sections,
  an issues panel, the recommendation marked **Advisory** with the confidence statement, and the
  status and history tab.
- `GET /ui/reviews/{review_id}`: the supervisor view with the summary, evidence, the proposed
  action, and Approve / Reject / Request changes buttons.
