# Phase 0 Research: Complaint Investigation Assistant

**Date**: 2026-10-19. All Technical Context unknowns are resolved below. R13 to R16 were added
after `/speckit-clarify` (clarification log CL-003 to CL-006).

## R1. Language and tooling

- **Decision**: Python 3.12+ with `uv` for environments and lockfile. `pyproject.toml` declares
  the `complaints` console script.
- **Rationale**: The constitution names Python. `uv` (installed locally) gives reproducible
  installs with one command (`uv sync`).
- **Alternatives considered**: pip + venv, which works but has no lockfile by default. Poetry is
  heavier and not installed.

## R2. Structured data store

- **Decision**: SQLite via stdlib `sqlite3`, with portable SQL in `schema.sql`. Foreign keys are
  enabled per connection, and CHECK constraints cover IDs and enums.
- **Rationale**: Zero install and a single file. `complaints db reset` recreates it
  deterministically, which meets the Sprint 1 DoD that the schema can be recreated reliably.
  Training scale is tiny.
- **Alternatives considered**: PostgreSQL (`psql` not installed; needs Docker or a service, which
  adds setup friction). The schema avoids SQLite-only types so it can be ported later.
  An ORM (SQLAlchemy) was rejected because hand-written parameterized SQL keeps the query pack and
  the code identical and readable for the exercise.

## R3. Policy retrieval (the RAG side)

- **Decision**: Chunk synthetic markdown policies by heading. Store the chunks in an SQLite FTS5
  table with metadata (`doc_id`, `title`, `version`, `effective_date`, `section`,
  `access_label`). Rank with BM25, return the top-k (default 3), and filter by the caller's
  allowed access labels.
- **Rationale**: Deterministic and testable, with no extra service or embedding API. The
  citation metadata is native. Policy vocabulary such as "non-sufficient funds", "card-not-present"
  and "fee reversal" is lexical, so BM25 performs well on it.
- **Alternatives considered**: Vector embeddings (Chroma/pgvector) need an embedding provider
  and are harder to test deterministically. `PolicySearch` is an interface, so an embedding
  retriever can replace it in a later sprint and be compared on the same eval set.

## R4. LLM provider and usage

- **Decision**: Anthropic Claude via the official `anthropic` Python SDK, model
  `claude-opus-5-5`. Calls use structured outputs (`client.messages.parse` with Pydantic
  schemas) and set `output_config.effort` explicitly (`medium` for summary and recommendation,
  `low` for the classification fallback). The server-side refusal fallback (`fallbacks:
  "default"` with its beta header) is on, and `stop_reason` is checked before any content is
  read. All calls go through the `LlmClient` protocol. `FakeLlmClient` returns fixed outputs for
  tests and offline demos (`LLM_PROVIDER=fake`).
- **Rationale**: Structured outputs guarantee the four-section shape and let us validate every
  cited ID against the evidence bundle before display, which is how generated text is kept out
  of the policy evidence section (Constitution III). The fake client keeps CI free and
  deterministic.
- **Guardrails**: The LLM receives only a masked evidence bundle. It has no tools and no
  database. Any cited fact ID or chunk ID not in the bundle invalidates the output, and the
  workflow moves the case to `FLAGGED_FOR_ANALYST`.
- **Alternatives considered**: Other providers were not considered further because the project
  has a single LLM integration and the team is on Claude. Template-only text (no LLM) remains
  the fallback output of `FakeLlmClient`.

## R5. Classification approach

- **Decision**: Keyword and rule classification over the controlled taxonomy runs first. If no
  rule matches, or more than one category matches, the LLM proposes up to 3 candidates with
  confidence. The case always sets `needs_human_confirmation=true` when more than one candidate
  exists or confidence is below 0.7.
- **Rationale**: Deterministic for common cases and auditable (it records which rule fired).
  The LLM only helps where rules are silent, and its uncertainty is always visible (Constitution
  IV and V).
- **Alternatives considered**: LLM-only classification is less reproducible, and the 95% target
  (SC-001) is easier to hold with rules first.

## R6. Orchestration: workflow versus agent

- **Decision**: A fixed state machine in `workflow/investigation.py`. Steps: load complaint, then
  triage, then gather facts, then retrieve policy, then check missing or contradictory evidence,
  then build the summary, then draft the recommendation, then route to review if required.
- **Rationale**: The spec's core flow is a fixed sequence. Constitution V allows an agent only
  when selecting among tools or coordinating open-ended steps adds value. Here it would only add
  risk: out-of-scope retrieval, which SC-005 bounds, and self-approval, which must never happen
  (SC-006).
- **Alternatives considered**: An agent using the Tool Runner with SQL and RAG tools was
  rejected for this feature. It can be revisited when investigations need open-ended follow-up
  queries.

## R7. Interface

- **Decision**: FastAPI JSON API plus Jinja2 server-rendered analyst and supervisor pages.
  Typer CLI for setup, data validation, summary and eval.
- **Rationale**: Typed request and response models via Pydantic, automatic OpenAPI docs and an
  easy `TestClient`. Server-rendered pages avoid a separate frontend build.
- **Alternatives considered**: Streamlit gives a quick UI but makes role-gated workflows and
  contract tests awkward. A React SPA is out of proportion for Sprint 1.

## R8. Identity and roles

- **Decision**: A stand-in identity. The `X-User-Id` request header is resolved against a seeded
  `app_user` table with a role (`ANALYST`, `SUPERVISOR`, `DELIVERY_REVIEWER`). Authorization is
  enforced in the service layer, not only in routes.
- **Rationale**: The spec assumes existing bank sign-in. This lets us test role and denial
  behavior without building authentication. It is clearly marked as not production auth.
- **Alternatives considered**: OAuth/OIDC is out of scope (spec Assumptions).

## R9. Audit immutability

- **Decision**: The `audit_event` and `complaint_status_history` tables have `BEFORE UPDATE` and
  `BEFORE DELETE` triggers that `RAISE(ABORT, ...)`. The audit row is written in the same
  transaction as the action it records. Refused edit attempts are themselves audited by the
  service.
- **Rationale**: Enforced at the data layer, so no code path can bypass it (FR-032).

## R10. Masking

- **Decision**: `domain/masking.py` masks account and card numbers to the last 4 digits, hides
  email and phone, and reduces date of birth to the year. It applies to everything sent to the
  LLM and to every view. Unmasked values are available only to the analyst assigned to the case,
  on explicit request, and that access is audited.
- **Rationale**: FR-015 and Constitution VII.

## R11. Logging and observability

- **Decision**: stdlib `logging` with a JSON formatter. Every log line carries `complaint_id`,
  `step` and `duration_ms`. LLM calls log the model, token usage and stop reason, but never the
  prompt bodies.
- **Rationale**: Constitution VIII. Step durations make SC-008 measurable.

## R12. Evaluation

- **Decision**: `eval/datasets/v1/cases.jsonl` holds 100 synthetic cases with expected category,
  urgency, key facts and must-not-retrieve IDs. `complaints eval run` writes per-case results to
  `eval/results/<timestamp>/`, plus summary metrics mapped to SC-001 through SC-009. Datasets are
  never edited in place: changes go into a new version (`v2/`).
- **Rationale**: Constitution VIII and the Sprint 1 DoD ("tested against versioned examples and
  documented failure categories").
- **Failure categories**: `WRONG_CATEGORY`, `WRONG_URGENCY`, `MISSED_FACT`, `WRONG_CUSTOMER_DATA`,
  `IRRELEVANT_RETRIEVAL`, `UNCITED_POLICY_CLAIM`, `INVENTED_VALUE`, `TIMEOUT`, `REFUSAL`.

## R13. Intake extraction: the prompt-based prototype (CL-003)

- **Decision**: A two-pass extractor in `domain/extraction.py`.
  1. **Deterministic pass**: regex and rules for amounts (`$`/`CAD` patterns), explicit IDs
     (`CUS-`, `ACC-`, card "ending NNNN"), and absolute or relative dates resolved against
     `received_at`.
  2. **LLM pass** (`IntakeExtraction` structured output, effort `low`) for the requested
     outcome, the authorization statement, the card-possession statement, and anything the
     rules missed.

  Every value carries `source_span` (start and end offsets plus the quoted text). **Span
  verification runs in code**: the quoted text must occur in the narrative at those offsets,
  otherwise the value is dropped and logged as `INVENTED_VALUE`. Unfilled fields are stored as
  `MISSING`. When both passes extract a field and disagree, the deterministic value wins and the
  conflict is recorded.
- **Rationale**: Meets "extraction must not invent" (Constitution IV) mechanically rather than
  by prompt instruction. Rules keep common fields deterministic and cheap.
- **Evaluation**: `eval/datasets/intake_v1/cases.jsonl` holds at least 40 synthetic narratives
  covering all 6 categories, missing fields, relative dates, multiple amounts and
  contradictions. The metrics are field accuracy (≥ 90%) and invented values (0), per SC-011.
  Failure categories: `MISSED_FIELD`, `WRONG_VALUE`, `INVENTED_VALUE`.
- **When it runs**: automatically at capture time, as actor `SYSTEM`, together with triage. This
  lets the unassigned queue show category and urgency before anyone has read the narrative
  (CL-004).
- **Alternatives considered**: LLM-only extraction (no deterministic floor, so harder to hit
  0 invented values). Rules-only (misses free-form outcome and authorization statements).

## R14. Business-hour clock for review due times (CL-006)

- **Decision**: `domain/business_time.py`, a pure function
  `add_business_time(start, minutes) -> datetime`. The calendar is Monday to Friday,
  09:00–17:00 in the `America/Toronto` zone (ET; the bank is Canadian, CAD) via `zoneinfo`.
  There are no holidays in this exercise (a project rule). A start outside business hours rolls
  forward to the next opening. `Clock` is injected so tests and the eval can simulate time.
  "Overdue" is computed when read (`now > due_at and decision is null`), never stored, so it
  can't go stale.
- **Rationale**: Deterministic and testable at boundaries (Friday 16:45 + 60 min = Monday
  09:45).
- **Alternatives considered**: a background scheduler that sets flags (more moving parts, and it
  risks drifting toward the auto-escalation that CL-006 rejects). A business-calendar library
  (not needed for a fixed Monday–Friday rule).

## R15. Claiming without double assignment (CL-004)

- **Decision**: An atomic conditional update:
  `UPDATE complaint SET assigned_analyst_id = ? WHERE complaint_id = ? AND assigned_analyst_id
  IS NULL`. `rowcount == 1` means claimed. `0` returns `ALREADY_CLAIMED`. The audit row is
  written in the same transaction. Reassignment requires role `SUPERVISOR` and a non-empty
  reason, and the previous analyst loses access immediately because access is checked against
  the current `assigned_analyst_id` on every request.
- **Rationale**: SQLite serializes writers, so the conditional update is race-free without
  extra locking.

## R16. Field reveal (CL-005)

- **Decision**: `POST /complaints/{id}/reveal {field, reason}` returns one unmasked value. The
  allowed fields are `account_number`, `card_number`, `email`, `phone` and `birth_date`. Only
  the assigned analyst may call it, and the reason must be at least 10 characters. Each call
  writes a `FIELD_REVEALED` audit event (field name and reason; never the value). The response
  is `Cache-Control: no-store`. The UI shows the value until the page is left and never keeps
  it. Masking stays the default in every other response. LLM bundles and drafts are built only
  from masked models, enforced by type: the `EvidenceBundle` fields are `Masked*` types.
- **Rationale**: Least privilege with a full audit trail (Constitution VII). Using types makes
  "never unmasked to the LLM" a compile-time habit rather than a convention.

## SQL/RAG decision matrix (seed for `docs/sql-rag-decision-matrix.md`)

| Information need | Technique | Why |
|---|---|---|
| Customer, account, transaction, complaint status, dates, counts | SQL (repositories) | Exact and joinable. Must never be generated. |
| Prior fee reversals and complaint history counts | SQL | Exact counts and filters |
| Applicable fee, dispute or escalation guidance | RAG (FTS5 BM25) with citation | Unstructured approved text |
| Narrative fields (amounts, IDs, dates) | Rules first, then LLM, with span verification in code | Must quote the narrative; never invented |
| Requested outcome, authorization and possession statements | LLM structured output with span verification | Free-form language; spans prove the source |
| Urgency | Deterministic rules | Project rules, testable at boundaries |
| Review due time / overdue | Deterministic business-hour clock | Project rule (CL-006); simulated in tests |
| Category | Rules first, then LLM fallback with candidates | Taxonomy is controlled, but narratives vary |
| Summary wording, recommendation, confidence statement, drafts | LLM (structured output) over a masked evidence bundle | Language generation, bounded by validated citations |
| Create or update a case, route a review, record a decision | Typed service and API action with role check | System action, must be authorized and audited |
| Approval or compensation decision | Human (Supervisor) | Constitution II |
