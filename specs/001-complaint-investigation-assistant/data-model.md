# Data Model: Complaint Investigation Assistant

**Date**: 2026-10-19. Persisted tables are listed first, then the derived (non-persisted)
models. All IDs are strings with fixed prefixes so they are readable in audit trails and
evaluation output.

## Persisted entities (SQLite)

### app_user
| Field | Type | Rules |
|---|---|---|
| user_id | TEXT PK | `USR-NNNN` |
| display_name | TEXT | synthetic |
| role | TEXT | `ANALYST` \| `SUPERVISOR` \| `DELIVERY_REVIEWER` |
| allowed_access_labels | TEXT | comma list, e.g. `PUBLIC,INTERNAL` |

### customer
| Field | Type | Rules |
|---|---|---|
| customer_id | TEXT PK | `CUS-NNNNN` |
| full_name | TEXT | synthetic, never used for matching |
| segment | TEXT | `RETAIL` \| `SMALL_BUSINESS` \| `PREMIER` |
| email, phone | TEXT | masked in all outputs |
| birth_year | INTEGER | |

### account
| Field | Type | Rules |
|---|---|---|
| account_id | TEXT PK | `ACC-NNNNN` |
| customer_id | TEXT FK → customer | required |
| product_type | TEXT | `CHEQUING` \| `SAVINGS` \| `CREDIT_CARD` \| `MORTGAGE` |
| account_number | TEXT | masked to last 4 |
| status | TEXT | `OPEN` \| `CLOSED` \| `FROZEN` |
| opened_on | DATE | |

### transaction
| Field | Type | Rules |
|---|---|---|
| transaction_id | TEXT PK | `TXN-NNNNNN` |
| account_id | TEXT FK → account | required |
| posted_at | DATETIME | ISO-8601 with offset |
| amount | NUMERIC | CAD, 2 dp; negative = debit |
| currency | TEXT | `CAD` |
| type | TEXT | `DEPOSIT` \| `PAYMENT` \| `PURCHASE` \| `FEE` \| `FEE_REVERSAL` \| `TRANSFER` |
| channel | TEXT | e.g. `CARD_NOT_PRESENT`, `BRANCH`, `ONLINE` |
| merchant | TEXT NULL | |
| status | TEXT | `PENDING` \| `POSTED` \| `REVERSED` |

### complaint
| Field | Type | Rules |
|---|---|---|
| complaint_id | TEXT PK | CHECK `CMP-YYYY-NNNNN` (5 digits) |
| customer_id | TEXT FK → customer | required |
| channel | TEXT | `PHONE` \| `BRANCH` \| `WEB` \| `EMAIL` \| `MOBILE` |
| received_at | DATETIME | required |
| narrative | TEXT | required; immutable (UPDATE trigger aborts) |
| requested_outcome | TEXT NULL | |
| kind | TEXT | `COMPLAINT` \| `SERVICE_REQUEST` |
| category | TEXT NULL | taxonomy value; set by triage |
| category_candidates | TEXT NULL | JSON list `[{category, confidence}]` |
| needs_human_confirmation | INTEGER | 0/1 |
| urgency | TEXT NULL | `CRITICAL` \| `HIGH` \| `MEDIUM` \| `STANDARD` \| `NEEDS_INFORMATION` |
| urgency_rule | TEXT NULL | ID of the rule that fired |
| status | TEXT | see state machine |
| assigned_analyst_id | TEXT FK → app_user NULL | NULL = in the unassigned queue; set only by atomic claim or Supervisor reassign (research R15) |
| claimed_at | DATETIME NULL | |

### intake_extraction (CL-003, research R13)
| Field | Type | Rules |
|---|---|---|
| id | INTEGER PK | |
| complaint_id | TEXT FK | |
| run_id | TEXT | `EXR-NNNNN`; one per extraction run; latest run is current |
| field | TEXT | `CUSTOMER_ID` \| `ACCOUNT_REF` \| `CARD_LAST4` \| `TXN_DATE` \| `AMOUNT` \| `CURRENCY` \| `MERCHANT` \| `REQUESTED_OUTCOME` \| `AUTHORIZATION_STATEMENT` \| `POSSESSION_STATEMENT` |
| status | TEXT | `EXTRACTED` \| `MISSING` \| `CONFLICT` |
| value | TEXT NULL | normalized (e.g. amount `2750.00`, date ISO); NULL when MISSING |
| span_start, span_end | INTEGER NULL | character offsets in `complaint.narrative` |
| span_text | TEXT NULL | must equal `narrative[span_start:span_end]` (CHECK in code; row rejected otherwise) |
| method | TEXT | `RULE` \| `LLM` |
| prompt_version | TEXT NULL | for LLM rows |
| extracted_at | DATETIME | |

`(complaint_id, run_id, field)` is unique. A field the category requires but which has status
`MISSING` becomes an `EvidenceIssue(kind=MISSING)` and can set urgency to `NEEDS_INFORMATION`
(rule U0).

### complaint_account / complaint_transaction (link tables)
`(complaint_id, account_id)` / `(complaint_id, transaction_id)`. **Rule**: the linked
account must belong to `complaint.customer_id`. Insert is rejected otherwise (enforced in the
repository and checked by a validation query).

### service_request
| Field | Type | Rules |
|---|---|---|
| service_request_id | TEXT PK | `SRQ-NNNNN` |
| customer_id | TEXT FK | |
| opened_at, closed_at | DATETIME | |
| type, status, notes | TEXT | |

### complaint_status_history (append-only)
| Field | Type | Rules |
|---|---|---|
| id | INTEGER PK | |
| complaint_id | TEXT FK | |
| from_status, to_status | TEXT | must be a legal transition |
| changed_at | DATETIME | |
| changed_by | TEXT | user ID or `SYSTEM` |
| reason | TEXT NULL | |

### policy_document / policy_chunk (+ `policy_chunk_fts` FTS5)
| Field | Type | Rules |
|---|---|---|
| doc_id | TEXT PK | `POL-<AREA>-NNN` |
| title, version | TEXT | |
| effective_date | DATE | |
| access_label | TEXT | `PUBLIC` \| `INTERNAL` \| `RESTRICTED` |
| chunk_id | TEXT PK | `<doc_id>#<section-slug>` |
| section | TEXT | heading path |
| text | TEXT | |

### recommendation (versioned)
| Field | Type | Rules |
|---|---|---|
| recommendation_id | TEXT PK | `REC-NNNNN` |
| complaint_id | TEXT FK | |
| version | INTEGER | starts at 1; `(complaint_id, version)` unique |
| proposed_action | TEXT | enum, see below |
| body | TEXT | advisory text |
| analysis_text | TEXT NULL | Output 2 `analysis_text`, shown under "System-generated analysis" in the summary |
| cited_fact_ids, cited_chunk_ids | TEXT | JSON lists; every ID must exist in the evidence bundle |
| unknowns | TEXT | JSON list |
| confidence_statement | TEXT | required |
| is_sensitive | INTEGER | derived from proposed_action |
| authored_by | TEXT | `SYSTEM` or analyst user ID |
| created_at | DATETIME | prior versions never modified |

`proposed_action`: `REQUEST_MORE_INFORMATION`, `EXPLAIN_NO_ACTION`, `PROPOSE_FEE_REVERSAL`,
`PROPOSE_COMPENSATION`, `ESCALATE_FRAUD`, `ESCALATE_SPECIALIST`, `CORRECT_RECORD`.
Sensitive actions are `PROPOSE_FEE_REVERSAL`, `PROPOSE_COMPENSATION`, `ESCALATE_FRAUD` and
`ESCALATE_SPECIALIST`.

### review_request
| Field | Type | Rules |
|---|---|---|
| review_id | TEXT PK | `REV-NNNNN` |
| complaint_id, recommendation_id | TEXT FK | |
| requested_by | TEXT | analyst user ID |
| reason_for_review | TEXT | e.g. `SENSITIVE_ACTION`, `URGENCY_HIGH` |
| decision | TEXT NULL | `APPROVED` \| `REJECTED` \| `CHANGES_REQUESTED` |
| decided_by | TEXT NULL | must be role SUPERVISOR and ≠ requested_by |
| decision_reason | TEXT NULL | required unless APPROVED |
| requested_at, decided_at | DATETIME | |
| urgency_at_request | TEXT | copy of complaint urgency when the review was requested |
| due_at | DATETIME NULL | CRITICAL: requested_at + 1 business hour; HIGH: + 1 business day (8 business hours); otherwise NULL (research R14) |

**Overdue** is derived, never stored: `decision IS NULL AND due_at IS NOT NULL AND now > due_at`.
The Supervisor queue is ordered by overdue first, then `due_at` ascending (NULLs last), then
`requested_at`.

### response_draft
`draft_id` (`DRF-NNNNN`), `complaint_id`, `kind` (`MISSING_INFO_REQUEST` \| `OUTCOME_RESPONSE`),
`body` (masked), `based_on_review_id` (required for OUTCOME_RESPONSE), `created_at`.
Drafts are never sent by the system.

### audit_event (append-only)
| Field | Type | Rules |
|---|---|---|
| event_id | INTEGER PK | |
| occurred_at | DATETIME | |
| actor | TEXT | user ID or `SYSTEM` or `LLM:<model>` |
| action | TEXT | e.g. `INTAKE_EXTRACTED`, `CLAIMED`, `CLAIM_REJECTED`, `REASSIGNED`, `FIELD_REVEALED` (field and reason only, never the value), `DATA_ACCESS`, `TRIAGE`, `RECOMMENDATION_CREATED`, `REVIEW_REQUESTED`, `REVIEW_DECIDED`, `STATUS_CHANGED`, `ACCESS_DENIED`, `AUDIT_EDIT_REFUSED`, `WORKFLOW_HALTED` |
| complaint_id | TEXT NULL | |
| evidence_refs | TEXT | JSON list of fact/chunk/record IDs |
| outcome | TEXT | `OK` \| `DENIED` \| `FAILED` |
| reason | TEXT NULL | |

## Complaint state machine

At capture, the actor `SYSTEM` runs **intake extraction and triage** (RECEIVED → TRIAGED,
NEEDS_INFORMATION or SERVICE_REQUEST). The complaint then sits in the unassigned queue.
**Claiming does not change status.** It sets `assigned_analyst_id`. Every transition after
triage requires the caller to be the assigned analyst (or the Supervisor, for review
decisions).

```text
RECEIVED ──intake+triage──► TRIAGED ──investigate──► INVESTIGATING ──► RECOMMENDATION_DRAFTED
   │                    │              │                  │
   │                    ▼              ▼                  ├─(not sensitive & urgency < HIGH)──► READY_FOR_RESPONSE
   │            NEEDS_INFORMATION  FLAGGED_FOR_ANALYST    │
   │           (missing fact)      (service/evidence      └─(sensitive or HIGH/CRITICAL)──► AWAITING_REVIEW
   │                               unavailable, invalid                                         │
   │                               citation, timeout)                    APPROVED ◄─────────────┤
   │                                                                     CHANGES_REQUESTED ─► RECOMMENDATION_DRAFTED (new version)
   │                                                                     REJECTED ─► INVESTIGATING
   ▼
SERVICE_REQUEST (kind=SERVICE_REQUEST; leaves complaint workflow)

APPROVED / READY_FOR_RESPONSE ──draft──► RESPONSE_DRAFTED ──analyst confirms sent──► CLOSED
NEEDS_INFORMATION / FLAGGED_FOR_ANALYST ──analyst resumes──► INVESTIGATING
```

Lifecycle stage mapping: Intake = RECEIVED; Triage = TRIAGED, NEEDS_INFORMATION;
Investigation = INVESTIGATING, FLAGGED_FOR_ANALYST; Recommendation = RECOMMENDATION_DRAFTED;
Approval = AWAITING_REVIEW, APPROVED, CHANGES_REQUESTED, REJECTED, READY_FOR_RESPONSE;
Response and closure = RESPONSE_DRAFTED, CLOSED.

**Guards**:
- No transition into `RESPONSE_DRAFTED` or `CLOSED` from a sensitive recommendation without an
  `APPROVED` review row (FR-025).
- `decided_by ≠ requested_by`, the decider must have role `SUPERVISOR`, and the actor must never
  be `SYSTEM` or `LLM:*` (FR-027).
- Every transition writes both `complaint_status_history` and `audit_event` in one transaction.
- Overdue reviews are never decided, escalated or reassigned automatically (FR-026a).

## Derived queue views

- **Unassigned queue** (analyst): `complaint_id`, `category`, `urgency`, `channel`,
  `received_at` where `assigned_analyst_id IS NULL AND kind = 'COMPLAINT'`. Ordered by urgency
  rank (CRITICAL, HIGH, NEEDS_INFORMATION, MEDIUM, STANDARD), then `received_at` ascending.
  **No narrative or personal data** (FR-034).
- **Review queue** (Supervisor): pending reviews with `is_overdue` and `due_at`, in the order
  described under review_request.

## Derived models (not persisted; Pydantic)

- **VerifiedFact**: `fact_id` (`<table>:<pk>:<field>`), `label`, `value` (masked),
  `source_table`, `source_id`, `observed_at`.
- **PolicyEvidence**: `chunk_id`, `doc_id`, `title`, `version`, `effective_date`, `section`,
  `excerpt`, `highlight_spans`, `score`.
- **GeneratedAnalysis**: `text`, `cited_fact_ids`, `cited_chunk_ids`; the text is labelled
  "System-generated".
- **HumanDecision**: from `review_request` rows with a decision.
- **EvidenceIssue**: `kind` (`MISSING` \| `CONTRADICTORY` \| `NAME_ONLY_MATCH` \|
  `FOREIGN_ACCOUNT` \| `NO_POLICY_FOUND`), `description`, `related_ids`.
- **Masked\* types** (`MaskedFact`, `MaskedNarrative`, …): the only types accepted by
  `EvidenceBundle` and the draft builder, so unmasked values can't reach the LLM or drafts
  (FR-015b, research R16).
- **CaseSummary**: `complaint_id`, `original_narrative`, `intake_fields[]`, `verified_facts[]`,
  `policy_evidence[]`, `generated_analysis`, `human_decisions[]`, `issues[]`,
  `triage {category, candidates, urgency, urgency_rule, needs_human_confirmation}`.

## Required evidence per category (drives MISSING detection)

| Category | Required facts |
|---|---|
| Fees | fee transaction (amount, posted_at), triggering transaction, balance-affecting deposits within ±1 day, prior fee reversals in the last 12 months |
| Card or transaction dispute | transaction (amount, merchant, channel, status), authorization statement, card possession statement, prior disputes for the same transaction |
| Digital banking | affected channel, error or event time, related service requests |
| Service quality | prior complaints and service requests, dates of contact |
| Mortgage servicing | mortgage account, payment transactions in the period |
| Account access | account status, related service requests, recent access events if recorded |

## Urgency rules (from the constitution; evaluated in order)

`U1 CRITICAL` → `U2 HIGH` (≥ 2,500, or ≥ 1,000 plus an unauthorized indicator) → `U3 MEDIUM`
(500–2,499.99) → `U4 STANDARD` (< 500 with no indicator). `U0 NEEDS_INFORMATION` applies when the
amount, transaction identity or authorization statement is missing and no CRITICAL indicator is
present. CRITICAL indicators always win, even when facts are missing.
