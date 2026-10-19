---

description: "Task list for 001 Complaint Investigation Assistant"
---

# Tasks: Complaint Investigation Assistant

**Input**: Design documents from `specs/001-complaint-investigation-assistant/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: INCLUDED. Constitution Principle VIII requires automated tests for validation,
classification, urgency and escalation, covering normal, boundary, denied and dependency-failure
cases. Within each story, write the tests first and confirm they FAIL before implementing.

**Organization**: Tasks are grouped by the user stories in spec.md. **Build order differs from
priority order**: US2 (triage and intake, P2) is built before US1 (summary, P1). US1's
required-evidence check needs the category and intake fields, and US2 carries the Sprint 1
intake prototype (plan.md § Delivery Phasing).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on unfinished tasks)
- **[Story]**: US1 to US6 from spec.md
- Paths are relative to the repository root. Python package: `src/complaint_assistant/`.

## Ground rules for every task (from the constitution and research)

- SQL is **parameterized only** (`?` placeholders). No f-strings, `%` or `.format` in SQL.
- Every state-changing service function writes its `audit_event` row (and its
  `complaint_status_history` row, for transitions) **in the same transaction** via
  `workflow/audit.py`.
- Anything sent to the LLM or placed in a draft must be built from `Masked*` types
  (`domain/masking.py`).
- Data is synthetic only. Never read `.env` directly in code or tests; use `config.Settings`
  (env vars).
- Log with `logging_setup.get_logger`, never `print`, except for CLI user-facing output via
  `typer.echo`.
- Before writing any Anthropic SDK code, load the `claude-api` skill and read its
  `python/claude-api/README.md`. Do not guess SDK signatures.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project skeleton, tooling and configuration.

- [ ] T001 Create the directory layout from plan.md, with empty `__init__.py` files in every package: `src/complaint_assistant/{db/repositories,domain,retrieval,llm/prompts,workflow,api/routes,api/templates,evaluation}`, `data/{policies,seed}`, `sql/queries`, `eval/datasets/{v1,intake_v1}`, `eval/results`, `tests/{unit,integration,contract}`, `var/` (git-ignored)
- [ ] T002 Create `pyproject.toml` for a `uv` project: `requires-python = ">=3.12"`; dependencies `fastapi`, `uvicorn[standard]`, `pydantic>=2`, `jinja2`, `typer`, `anthropic`; dev group `pytest`, `httpx`, `ruff`; src layout (`[tool.hatch.build.targets.wheel] packages = ["src/complaint_assistant"]`); `[project.scripts] complaints = "complaint_assistant.cli:app"`; then run `uv sync` and commit `uv.lock`
- [ ] T003 [P] Create `.gitignore` (`var/`, `.env`, `__pycache__/`, `.venv/`, `.pytest_cache/`, `.ruff_cache/`) and `.env.example` listing, with comments and no real values: `ANTHROPIC_API_KEY=`, `LLM_PROVIDER=fake` (`fake|anthropic`), `DATABASE_PATH=var/complaints.db`, `POLICY_DIR=data/policies`, `LOG_LEVEL=INFO`, `CLOCK=system` (`system|simulated`)
- [ ] T004 [P] Add `[tool.ruff]` (line-length 100, select `E,F,I,B,S`) and `[tool.pytest.ini_options]` (`testpaths = ["tests"]`, `addopts = "-q"`) to `pyproject.toml`
- [ ] T005 [P] Implement `Settings` in `src/complaint_assistant/config.py`: a frozen dataclass loaded from `os.environ`, with fields `llm_provider`, `database_path`, `policy_dir`, `log_level`, `clock`, `anthropic_model = "claude-opus-5-5"`. `has_api_key()` returns a bool and never exposes the value. Validate that `llm_provider ∈ {fake, anthropic}`, and raise a clear error when `anthropic` is selected without a key.
- [ ] T006 [P] Implement JSON structured logging in `src/complaint_assistant/logging_setup.py`: `configure_logging(level)` and `get_logger(name)`. The JSON formatter emits `ts`, `level`, `logger`, `msg` and any `extra` keys among `complaint_id`, `step`, `duration_ms`, `actor`, `model`, `stop_reason`, `input_tokens`, `output_tokens`, `prompt_version`. Never log prompt bodies or unmasked values.
- [ ] T007 [P] Create `README.md` with: the project purpose (1 paragraph), prerequisites, `uv sync`, `cp .env.example .env`, `uv run complaints db reset`, `uv run pytest`, and links to `specs/001-complaint-investigation-assistant/quickstart.md` and `docs/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, seed data, the policy index, shared domain types, audit, the LLM
abstraction and API scaffolding. Sprint 1 DoD items (schema, seed data, query pack, setup
utility, decision matrix) are completed here.

**⚠️ CRITICAL**: No user story work starts until this phase is complete.

### Schema and database access

- [ ] T008 Write `src/complaint_assistant/db/schema.sql` with every table from data-model.md: `app_user`, `customer`, `account`, `"transaction"`, `complaint`, `complaint_account`, `complaint_transaction`, `service_request`, `complaint_status_history`, `policy_document`, `policy_chunk`, `policy_chunk_fts` (FTS5 over `text` and `section`, `content='policy_chunk'`), `intake_extraction`, `recommendation`, `review_request`, `response_draft` and `audit_event`. Required constraints:
  - `complaint_id` CHECK `GLOB 'CMP-[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9][0-9]'`
  - `role` CHECK `IN ('ANALYST','SUPERVISOR','DELIVERY_REVIEWER')`
  - `urgency` CHECK `IN ('CRITICAL','HIGH','MEDIUM','STANDARD','NEEDS_INFORMATION')`, nullable
  - `kind` CHECK `IN ('COMPLAINT','SERVICE_REQUEST')`
  - `complaint.status` CHECK over: RECEIVED, TRIAGED, NEEDS_INFORMATION, SERVICE_REQUEST, INVESTIGATING, FLAGGED_FOR_ANALYST, RECOMMENDATION_DRAFTED, AWAITING_REVIEW, APPROVED, CHANGES_REQUESTED, REJECTED, READY_FOR_RESPONSE, RESPONSE_DRAFTED, CLOSED
  - `intake_extraction.status` CHECK `IN ('EXTRACTED','MISSING','CONFLICT')`; `method` CHECK `IN ('RULE','LLM')`; UNIQUE `(complaint_id, run_id, field)`
  - `recommendation` UNIQUE `(complaint_id, version)`, including the `analysis_text TEXT NULL` column
  - `review_request.decision` CHECK `IN ('APPROVED','REJECTED','CHANGES_REQUESTED')` or NULL; columns `urgency_at_request TEXT NOT NULL`, `due_at TEXT NULL`
  - `audit_event.outcome` CHECK `IN ('OK','DENIED','FAILED')`
  - Triggers: `BEFORE UPDATE OF narrative ON complaint` → `RAISE(ABORT,'narrative is immutable')`; `BEFORE UPDATE` and `BEFORE DELETE` on `audit_event` and `complaint_status_history` → `RAISE(ABORT,'append-only')`
  - Foreign keys on every `*_id` reference. Timestamps stored as ISO-8601 TEXT with offset.
- [ ] T009 Implement `src/complaint_assistant/db/connection.py`: `connect(path) -> sqlite3.Connection` (sets `PRAGMA foreign_keys=ON`, `row_factory=sqlite3.Row`, `isolation_level=None`); a `transaction(conn)` context manager (`BEGIN IMMEDIATE` … `COMMIT`/`ROLLBACK`); `init_schema(conn)`, which executes `schema.sql`
- [ ] T010 [P] Define the shared domain types in `src/complaint_assistant/domain/models.py`:
  - Enums `Role`, `Category` (`FEES`, `CARD_TRANSACTION_DISPUTE`, `DIGITAL_BANKING`, `SERVICE_QUALITY`, `MORTGAGE_SERVICING`, `ACCOUNT_ACCESS`), `Urgency`, `ComplaintStatus`, `Kind`, `ProposedAction` (`REQUEST_MORE_INFORMATION`, `EXPLAIN_NO_ACTION`, `PROPOSE_FEE_REVERSAL`, `PROPOSE_COMPENSATION`, `ESCALATE_FRAUD`, `ESCALATE_SPECIALIST`, `CORRECT_RECORD`), `IssueKind` (`MISSING`, `CONTRADICTORY`, `NAME_ONLY_MATCH`, `FOREIGN_ACCOUNT`, `NO_POLICY_FOUND`), `IntakeField`, `IntakeStatus`, `Decision`
  - `SENSITIVE_ACTIONS = {PROPOSE_FEE_REVERSAL, PROPOSE_COMPENSATION, ESCALATE_FRAUD, ESCALATE_SPECIALIST}`
  - Pydantic models `VerifiedFact`, `PolicyEvidence`, `GeneratedAnalysis`, `HumanDecision`, `EvidenceIssue`, `IntakeFieldValue`, `Triage`, `CaseSummary`, `RecommendationOut`, `ReviewOut`, with fields exactly as in data-model.md § Derived models and contracts/http-api.md
  - `ALLOWED_TRANSITIONS: dict[ComplaintStatus, set[ComplaintStatus]]`, transcribed from the data-model.md state machine
- [ ] T011 [P] Implement masking in `src/complaint_assistant/domain/masking.py`: `mask_account(num)` (last 4 digits, e.g. `••••4421`), `mask_email`, `mask_phone` (fully hidden as `[hidden]`), `birth_year_only`, and `mask_narrative(text) -> (masked_text, token_map)`, which replaces account/card-like digit runs of 5 or more, emails and phones with `[ACCOUNT_n]`/`[EMAIL_n]`/`[PHONE_n]` and keeps an offset map back to the original. Also the frozen Pydantic types `MaskedFact`, `MaskedNarrative` and `EvidenceBundle`, whose fields accept only masked types (contracts/llm-outputs.md § EvidenceBundle), and `contains_unmasked_pii(text) -> bool` (regex: 5 or more consecutive digits, email, phone)
- [ ] T012 Implement the audit and status writer in `src/complaint_assistant/workflow/audit.py`: `write_audit(conn, *, actor, action, complaint_id=None, evidence_refs=(), outcome="OK", reason=None)` and `change_status(conn, complaint_id, to_status, *, actor, reason=None)`. `change_status` raises `InvalidTransition` unless the move is in `ALLOWED_TRANSITIONS`, then updates `complaint.status` and inserts both the status-history and `STATUS_CHANGED` audit rows. The caller owns the transaction.
- [ ] T013 [P] Implement the clock abstraction in `src/complaint_assistant/domain/business_time.py`: a `Clock` protocol with `now() -> datetime` (tz-aware), `SystemClock`, `SimulatedClock(start)` with `set(dt)` and `advance(minutes)`, and `get_clock(settings)`. The business-hour arithmetic is added in T079.
- [ ] T014 Implement user and customer-side repositories (parameterized SQL only) in `src/complaint_assistant/db/repositories/`:
  - `users.py`: `get_user`
  - `customers.py`: `get_customer`
  - `accounts.py`: `get_accounts_for_customer`, `get_account_owned_by(customer_id, account_id)`, which returns None if the account belongs to another customer
  - `transactions.py`: `list_for_accounts(account_ids, since, until)`, `get_transaction_owned_by(customer_id, transaction_id)`
  - `service_requests.py`: `list_for_customer`

  Every read takes `customer_id` and filters by it.
- [ ] T015 Implement `src/complaint_assistant/db/repositories/complaints.py`:
  - `insert_complaint` (status `RECEIVED`, `assigned_analyst_id` NULL)
  - `get_complaint`
  - `update_triage(complaint_id, category, candidates_json, needs_confirmation, urgency, urgency_rule, kind)`
  - `link_account`, which rejects the link when the account's `customer_id` ≠ the complaint's (`ValueError("foreign account")`)
  - `link_transaction`, with the same ownership rule
  - `list_unassigned()`, which selects only `complaint_id, category, urgency, channel, received_at` where `assigned_analyst_id IS NULL AND kind='COMPLAINT'`, ordered by urgency rank CRITICAL, HIGH, NEEDS_INFORMATION, MEDIUM, STANDARD (then NULL), then `received_at` ascending
  - `list_visible_to(user)`

### Synthetic data, policies and Sprint 1 DoD utilities

- [ ] T016 [P] Hand-author the scenario fixtures in `data/seed/scenarios.json` (all fictional):
  - Users: `USR-0001`, `USR-0002` and `USR-0003` (ANALYST), `USR-0101` (SUPERVISOR), `USR-0201` (DELIVERY_REVIEWER), with `allowed_access_labels` `PUBLIC,INTERNAL` for analysts and supervisors
  - **Jordan Lee** `CUS-10001`, chequing `ACC-20001`, `CMP-2026-00042` (narrative from `Requirements documents/…background…txt`, channel WEB): scheduled payment `TXN-000310` posted `2026-03-04T09:30:00-05:00`; NSF fee `TXN-000311` −45.00 posted `2026-03-04T10:02:00-05:00`; deposit `TXN-000312` posted `2026-03-04T13:15:00-05:00`; prior `FEE_REVERSAL` `TXN-000201` posted `2026-01-12`
  - **Maya Chen** `CUS-10492`, credit card `ACC-20492` (number ending 4421), `CMP-2026-00481` (narrative from the domain guide §11.1, channel MOBILE, received `2026-10-14T09:12:00-04:00`): purchase `TXN-000481` −2750.00 CAD, `CARD_NOT_PRESENT`, merchant "Northstar Electronics", POSTED
  - Same family name: `CMP-2026-00090` (Alex Rivera `CUS-10090`) and `CMP-2026-00091` (Sam Rivera `CUS-10091`), each with their own accounts and fee complaints
  - Foreign account: `CMP-2026-00095`, whose narrative cites an account number belonging to a different customer
  - Ambiguous fees plus service quality: `CMP-2026-00096`
  - Service request "Please update my mailing address": `CMP-2026-00097`
  - Account takeover (Critical): `CMP-2026-00098`

  All complaints are unassigned.
- [ ] T017 [P] Write a deterministic generator `data/seed/generate_seed.py` (`random.Random(20261019)`) that writes `data/seed/generated.json` with about 45 more customers, about 75 accounts, about 290 transactions, about 110 complaints spread across all 6 categories and urgency levels, and about 20 service requests. IDs follow the data-model formats and never collide with `scenarios.json`. Commit the generated JSON so a reset doesn't depend on running the generator.
- [ ] T018 [P] Write 8 synthetic policy documents in `data/policies/*.md`, each with YAML front-matter (`doc_id`, `title`, `version`, `effective_date`, `access_label`) and numbered `##` sections:
  - `POL-FEE-001` Account Fee Guide v3.1, effective 2026-01-01, INTERNAL, including "## 4.2 NSF fee reversal" (one goodwill reversal per rolling 12 months; deposits posted after the triggering item do not prevent the fee)
  - `POL-DSP-001` Card Dispute Procedure
  - `POL-ESC-001` Escalation Matrix (urgency to route; Critical/High to Supervisor)
  - `POL-DIG-001` Digital Banking Support Guide
  - `POL-SVC-001` Service Quality Standards
  - `POL-MTG-001` Mortgage Servicing Guide
  - `POL-ACC-001` Account Access Procedure
  - `POL-FRD-001` Fraud Investigation Playbook, RESTRICTED, used to test access filtering

  Add a header line to every file: "Synthetic training document. Not real bank policy."
- [ ] T019 Implement the policy chunker in `src/complaint_assistant/retrieval/chunker.py`: parse the front-matter (reject a document missing any of the 5 fields with `PolicyFormatError`), split on `##`/`###` headings into chunks with `chunk_id = f"{doc_id}#{slug(section)}"`, and return `list[PolicyChunk]`
- [ ] T020 Implement `src/complaint_assistant/retrieval/policy_search.py`: `index_policies(conn, policy_dir)` (rebuilds `policy_document`, `policy_chunk` and the FTS5 table in one transaction) and `search(conn, query, allowed_labels, k=3) -> list[PolicyEvidence]`, using `bm25(policy_chunk_fts)`, filtering `access_label IN allowed_labels`, and adding `highlight_spans` for the query-term offsets. Raise `RetrievalUnavailable` on `sqlite3.OperationalError` (for example, a missing FTS table).
- [ ] T021 Implement the seed loader in `src/complaint_assistant/db/seed.py`: `load_seed(conn, seed_dir)` inserts `scenarios.json` and then `generated.json` in FK order inside one transaction, links complaint accounts and transactions via `complaints.link_*` (so ownership is enforced), and returns row counts per table. Narratives are inserted verbatim. Intake and triage are **not** run here; T049 runs them.
- [ ] T022 Implement the CLI database commands in `src/complaint_assistant/cli.py` (Typer, exit codes per contracts/cli.md):
  - `db init [--path] [--force]`
  - `db seed [--fixtures data/seed]`
  - `db reset`, which runs init --force, then seed, then `policies index`, then `intake ingest-seeded` (the last step is added in T055)
  - `db summary` (counts by status, category, urgency and transaction type; policies indexed)
  - `policies index [--dir]`

  Each command supports `--json`.
- [ ] T023 Implement `db validate` in `src/complaint_assistant/cli.py` with the checks in `src/complaint_assistant/db/validate.py`:
  - FK integrity (`PRAGMA foreign_key_check`)
  - ID formats for `CUS-`, `ACC-`, `TXN-`, `CMP-`, `USR-` and `SRQ-`
  - Zero complaint↔account links with mismatched customers
  - Zero orphan links
  - The presence of the narrative-immutability trigger and both append-only triggers (query `sqlite_master`)

  Print a pass/fail line per check. Exit 0 if all pass, otherwise 1.
- [ ] T024 [P] Write the Sprint 1 query pack in `sql/queries/`, with one `NN_name.sql` and one `NN_name.expected.json` per query:
  - `01` complaints by status
  - `02` complaints by category and urgency
  - `03` Jordan Lee's transactions on 2026-03-04 ordered by `posted_at`
  - `04` fee reversals per customer in the last 12 months before a given date (parameter)
  - `05` complaint↔account ownership violations (expect 0 rows)
  - `06` unassigned queue order
  - `07` audit events for a complaint in time order
  - `08` open service requests per customer

  Each `.sql` file starts with a comment stating its purpose and parameters. Expected results are captured from a fresh `db reset`.
- [ ] T025 Implement `queries run [--check]` in `src/complaint_assistant/cli.py`: execute each `sql/queries/*.sql` (parameters from a `-- params: {...}` header), compare with `*.expected.json` when `--check` is passed, print PASS/FAIL per query, exit 1 on any FAIL
- [ ] T026 [P] Write `docs/sql-rag-decision-matrix.md` from research.md § SQL/RAG decision matrix, adding one worked example per row drawn from the Jordan Lee and Maya Chen scenarios

### LLM abstraction

- [ ] T027 Define the LLM interface in `src/complaint_assistant/llm/client.py`:
  - `LlmClient` protocol with `extract_intake(masked_narrative) -> IntakeExtractionOut`, `classify_fallback(bundle) -> ClassificationFallbackOut`, `analyze_and_recommend(bundle) -> AnalysisAndRecommendationOut` and `draft_response(bundle, kind) -> ResponseDraftOut`
  - Pydantic output models exactly as in contracts/llm-outputs.md (Outputs 0 to 3)
  - Exceptions `LlmUnavailable` and `LlmRefusal(stop_reason)`
  - `get_llm_client(settings)`
- [ ] T028 [P] Implement `FakeLlmClient` in `src/complaint_assistant/llm/fake_client.py`: deterministic outputs derived only from the input. Extraction quotes real substrings for the requested outcome and authorization/possession statements using fixed regexes. The classifier returns candidates from keyword overlap. `analyze_and_recommend` cites every fact and chunk ID in the bundle, picks `REQUEST_MORE_INFORMATION` when issues exist and `EXPLAIN_NO_ACTION` otherwise, and writes a templated confidence statement. The client records every input in `self.calls` so tests can assert that no unmasked PII was sent. Constructor flags `fail_with: Literal[None, "unavailable", "refusal"]` let tests simulate dependency failures.
- [ ] T029 Implement `AnthropicLlmClient` in `src/complaint_assistant/llm/anthropic_client.py`, after reading the `claude-api` skill's `python/claude-api/README.md`:
  - Model `settings.anthropic_model` (`claude-opus-5-5`)
  - Structured outputs via `client.messages.parse` with the T027 Pydantic models
  - `output_config.effort`: `low` for intake and classification, `medium` for analysis and drafts
  - The server-side refusal fallback as documented in the skill (enabled by default)
  - Check `stop_reason` before reading content: `refusal` or `max_tokens` raises `LlmRefusal`; SDK connection, rate-limit and 5xx errors raise `LlmUnavailable` (catch typed SDK exceptions most-specific first)
  - Load the system prompt from `llm/prompts/<name>.md`, whose first line is `version: <x>`
  - Log the model, stop reason, token usage and prompt version, never prompt text
- [ ] T030 [P] Create the versioned prompt files: `src/complaint_assistant/llm/prompts/intake_extraction.md`, `classification_fallback.md`, `analysis_recommendation.md` and `response_draft.md`. Each starts with `version: 1` and states the rules from contracts/llm-outputs.md (quote verbatim or return null; cite only IDs in the bundle; never present analysis as policy; never include identifiers that are not in the masked input).

### API scaffolding and test harness

- [ ] T031 Implement the API scaffolding:
  - `src/complaint_assistant/api/errors.py`: `ApiError(code, http_status, message, next_step)` and an exception handler that renders `{"error": {...}}` per contracts/http-api.md, with codes `UNAUTHENTICATED`, `FORBIDDEN`, `NOT_FOUND`, `INVALID_STATE`, `SELF_APPROVAL_DENIED`, `ALREADY_CLAIMED`, `DEPENDENCY_UNAVAILABLE` and `VALIDATION_ERROR`
  - `src/complaint_assistant/api/auth.py`: a `current_user` dependency that resolves `X-User-Id` through `users.get_user` and raises 401 when unknown, and `require_role(*roles)`
  - `src/complaint_assistant/api/app.py`: `create_app(settings, conn_factory, clock, llm)` mounting routers under `/api/v1` and `/ui`, Jinja2 templates, and `app = create_app(Settings.from_env(), …)`
- [ ] T032 Create the test harness in `tests/conftest.py`: fixtures `settings` (`LLM_PROVIDER=fake`, temp DB path), `conn` (fresh schema plus `load_seed` plus `index_policies`), `clock` (`SimulatedClock` at `2026-10-19T10:00:00-04:00`), `fake_llm`, `client` (FastAPI `TestClient` wired to those), and helper `as_user(user_id)` that returns headers
- [ ] T033 [P] Write `tests/integration/test_schema.py`. Assert:
  - An invalid complaint ID (`CMP-26-1`) is rejected
  - Updating `complaint.narrative` aborts with "narrative is immutable"
  - UPDATE and DELETE on `audit_event` and `complaint_status_history` abort with "append-only"
  - Linking an account owned by another customer raises `ValueError("foreign account")`
  - `db validate` passes on fresh seed data
- [ ] T034 [P] Write `tests/integration/test_reset_and_queries.py`: run `db reset` twice via the Typer `CliRunner` and assert identical `db summary --json` output; run `queries run --check` and assert exit 0
- [ ] T035 [P] Write `tests/unit/test_masking.py` (account → `••••4421`; email and phone hidden; `mask_narrative` round-trip offsets; `contains_unmasked_pii` true for `4519 8822 1093 4421`, false for masked text) and `tests/unit/test_chunker_search.py` (front-matter rejection; `search("NSF fee reversal")` returns `POL-FEE-001#4-2-nsf-fee-reversal` first; RESTRICTED `POL-FRD-001` is never returned for labels `PUBLIC,INTERNAL`; a dropped FTS table raises `RetrievalUnavailable`)

**Checkpoint**: `uv run complaints db reset && uv run complaints db validate && uv run complaints queries run --check` passes. Schema, seed data, query pack, setup utility and decision matrix (Sprint 1 DoD) are in place.

---

## Phase 3: User Story 2 - Intake, classification and urgency triage (Priority: P2) 🎯 MVP (Sprint 1)

**Goal**: At capture, extract structured fields from the narrative (each value quoting its span;
missing fields recorded, never invented), classify against the taxonomy, set urgency by rule,
and place complaints in an urgency-sorted queue that analysts claim and Supervisors reassign.
Covers FR-002, FR-004, FR-005a/b, FR-016 to FR-018, FR-033 to FR-036, and backlog
US-002.1 to US-002.10.

**Independent Test**: After `db reset`, `GET /api/v1/queue` lists `CMP-2026-00098` (Critical),
then `CMP-2026-00481` (High, rule `U2`), and so on, with no narrative. `GET
/complaints/CMP-2026-00481/intake` (after claiming) shows AMOUNT `2750.00` with span "$2,750".
`complaints eval run --suite intake --llm fake` exits 0 (SC-011).

### Tests for User Story 2 (write first; must fail)

- [ ] T036 [P] [US2] Write `tests/unit/test_urgency.py` (parametrized, with no other indicators unless stated):
  - CAD 499.99 → STANDARD/U4; 500.00 → MEDIUM/U3; 2499.99 → MEDIUM/U3; 2500.00 → HIGH/U2
  - 1000.00 with an unauthorized indicator → HIGH/U2; 999.99 with an unauthorized indicator → MEDIUM/U3
  - Active account takeover → CRITICAL/U1, even when the amount is missing
  - Amount missing (no critical indicator) → NEEDS_INFORMATION/U0
  - Transaction identity missing for a card dispute → NEEDS_INFORMATION/U0
- [ ] T037 [P] [US2] Write `tests/unit/test_extraction.py`:
  - Maya's narrative → AMOUNT `2750.00` with span text `$2,750`; AUTHORIZATION_STATEMENT quotes `I do not recognize`; POSSESSION_STATEMENT quotes `My card is still with me`; TXN_DATE resolves "yesterday" to `2026-10-13` from `received_at`
  - Jordan's narrative → AMOUNT `45.00`; ACCOUNT_REF MISSING; REQUESTED_OUTCOME quotes `I want the fee reversed and an explanation`
  - An LLM quote not present in the narrative is dropped, recorded as MISSING, and logged as `INVENTED_VALUE`
  - Rule and LLM values disagreeing → CONFLICT, with the rule value kept
  - Every EXTRACTED row satisfies `narrative[span_start:span_end] == span_text`
- [ ] T038 [P] [US2] Write `tests/unit/test_classification.py`:
  - "non-sufficient funds fee" → FEES with the rule ID recorded and `needs_human_confirmation=False`
  - Fees plus "nobody called me back" → candidates [FEES, SERVICE_QUALITY] and `needs_human_confirmation=True`
  - No rule match → LLM fallback is used; a top candidate below 0.7 confidence → `needs_human_confirmation=True`
  - "Please update my mailing address" → kind SERVICE_REQUEST
- [ ] T039 [P] [US2] Write `tests/integration/test_intake_pipeline.py`: `capture_complaint` for each scenario fixture produces the expected status (TRIAGED, NEEDS_INFORMATION or SERVICE_REQUEST), `intake_extraction` rows with one `run_id`, and audit actions `INTAKE_EXTRACTED`, `TRIAGE` and `STATUS_CHANGED` with actor `SYSTEM`. With `FakeLlmClient(fail_with="unavailable")`, rules-only extraction still completes, and the LLM-only fields are MISSING with an audit `outcome=FAILED`.
- [ ] T040 [P] [US2] Write `tests/contract/test_api_queue.py`:
  - `GET /api/v1/queue` order is CRITICAL, HIGH, NEEDS_INFORMATION, MEDIUM, STANDARD, then oldest first, and the response keys are exactly `{complaint_id, category, urgency, channel, received_at}`
  - Claim → 200; a second claim by another analyst → 409 `ALREADY_CLAIMED`; both are audited
  - A Supervisor reassigning with a reason → 200 and `REASSIGNED` is audited; the previous analyst then gets 404 on `GET /complaints/{id}`
  - Reassigning without a reason → 422
  - An analyst calling reassign → 403
- [ ] T041 [P] [US2] Write `tests/contract/test_api_intake.py`: `GET /complaints/{id}/intake` shape per contracts/http-api.md for the assigned analyst; an unassigned analyst gets 404 and `ACCESS_DENIED` is audited; the Delivery Reviewer gets 200 (read-only)

### Implementation for User Story 2

- [ ] T042 [P] [US2] Implement the taxonomy rules in `src/complaint_assistant/domain/taxonomy.py`: `KEYWORD_RULES: list[Rule(id, category, patterns)]` (case-insensitive regexes, at least 3 per category, e.g. `FEES`: `non-sufficient funds|nsf|overdraft fee|service charge|fee`), `SERVICE_REQUEST_PATTERNS` (address change, card replacement, statement copy), and `match_rules(text) -> list[(rule_id, Category)]`
- [ ] T043 [P] [US2] Implement the urgency rules in `src/complaint_assistant/domain/urgency.py`:
  - `UrgencyInput(amount: Decimal|None, has_transaction_identity: bool, has_authorization_statement: bool|None, indicators: set[str])`, with indicators drawn from `{ACTIVE_TAKEOVER, SAFETY_RISK, REPEATED_UNAUTHORIZED, CANNOT_SECURE_ACCESS, UNAUTHORIZED, VULNERABILITY, REPEAT_IMPACT}`
  - `assess(inp) -> (Urgency, rule_id)` evaluated in the order: U1 CRITICAL if any of the first four indicators, then U0 NEEDS_INFORMATION if the amount, transaction identity or authorization statement is missing for categories that require it, then U2 HIGH if amount ≥ 2500 or (amount ≥ 1000 and UNAUTHORIZED), then U3 MEDIUM if 500 ≤ amount ≤ 2499.99, otherwise U4 STANDARD
  - Use `Decimal` only, never float
- [ ] T044 [US2] Implement intake extraction in `src/complaint_assistant/domain/extraction.py` (research R13):
  - `extract_rules(narrative, received_at) -> dict[IntakeField, IntakeFieldValue]` covering amounts (`$`/`CAD` with optional commas and decimals), IDs (`CUS-\d{5}`, `ACC-\d{5}`), card last 4 ("ending 4421"), and dates (ISO, "Month D", "yesterday", "today" relative to `received_at`)
  - `extract(narrative, received_at, llm) -> list[IntakeFieldValue]`: masks the narrative with `mask_narrative`, calls `llm.extract_intake` only for fields the rules didn't fill, maps quotes back to original offsets, verifies `narrative[start:end] == quote` (otherwise drops the value and logs `INVENTED_VALUE`), marks CONFLICT when rule and LLM disagree, and marks every remaining field MISSING
  - Must not raise on an LLM failure; returns the rules-only result plus a `degraded=True` flag
- [ ] T045 [US2] Implement classification in `src/complaint_assistant/domain/classification.py`: `classify(narrative, bundle, llm) -> ClassificationResult(kind, category, candidates, needs_human_confirmation, rule_id)`. Check service-request patterns first. One matched category means that category with confidence 1.0. Several matches give a candidate per category, confirmation required, and the first-listed category as primary. No match calls `llm.classify_fallback`, which requires confirmation when there is more than one candidate or the top confidence is below 0.7. LLM failure means `category=None` and confirmation required.
- [ ] T046 [P] [US2] Implement `src/complaint_assistant/db/repositories/intake.py`: `insert_run(complaint_id, run_id, values)` and `get_current_run(complaint_id)` (latest `run_id`), with `run_id` format `EXR-NNNNN` from a sequence query
- [ ] T047 [US2] Implement the capture pipeline in `src/complaint_assistant/workflow/intake.py`. `capture_complaint(conn, payload, *, llm, clock)` runs in one transaction:
  1. Insert the complaint (status RECEIVED)
  2. Extract; write rows; audit `INTAKE_EXTRACTED` with the field statuses in `evidence_refs`
  3. Classify; derive `UrgencyInput` from the extraction and indicators (indicator phrases list in `urgency.py`)
  4. Update triage; audit `TRIAGE` with the rule IDs
  5. `change_status` to SERVICE_REQUEST, NEEDS_INFORMATION or TRIAGED

  `rerun_intake(conn, complaint_id, …)` writes a new run and re-triages only if status ∈ {RECEIVED, TRIAGED, NEEDS_INFORMATION}.
- [ ] T048 [US2] Implement assignment in `src/complaint_assistant/workflow/assignment.py` (research R15):
  - `claim(conn, complaint_id, user)`: requires role ANALYST; runs `UPDATE complaint SET assigned_analyst_id=?, claimed_at=? WHERE complaint_id=? AND assigned_analyst_id IS NULL`; rowcount 0 raises `AlreadyClaimed` and audits `CLAIM_REJECTED`; otherwise audits `CLAIMED`
  - `reassign(conn, complaint_id, to_analyst_id, reason, user)`: requires role SUPERVISOR, a non-empty reason and a target with role ANALYST; audits `REASSIGNED` with the from/to IDs
  - `can_access(user, complaint)`: ANALYST only if they are the assigned analyst; SUPERVISOR if a review exists or for reassignment; DELIVERY_REVIEWER read-only
- [ ] T049 [US2] Add the CLI intake commands in `src/complaint_assistant/cli.py`:
  - `intake ingest FILE.jsonl` (each line a complaint payload; calls `capture_complaint`; prints the ID and urgency)
  - `intake ingest-seeded` (runs `capture_complaint`'s steps 2 to 5 for every seeded complaint in status RECEIVED; used by `db reset`)
  - `intake run CMP-…` (calls `rerun_intake` and prints fields with spans)
- [ ] T050 [US2] Implement the routes:
  - `src/complaint_assistant/api/routes/queue.py`: `GET /queue` (A, S); `POST /complaints/{id}/claim` (A); `POST /complaints/{id}/reassign` (S; body `{to_analyst_id, reason}`, reason required)
  - `src/complaint_assistant/api/routes/complaints.py`: `GET /complaints`, `GET /complaints/{id}` (enforce `can_access` and return 404 when out of scope; audit `DATA_ACCESS` or `ACCESS_DENIED`; narrative returned verbatim)
  - `src/complaint_assistant/api/routes/intake.py`: `GET /complaints/{id}/intake`
- [ ] T051 [P] [US2] Create `src/complaint_assistant/api/templates/base.html` (shared layout with the current user and role shown) and `queue.html` (the unassigned queue table with a Claim button per row; urgency badges; no narrative), served at `GET /ui/queue`
- [ ] T052 [P] [US2] Author `eval/datasets/intake_v1/cases.jsonl` with at least 40 synthetic narratives, each `{case_id, narrative, received_at, expected: {FIELD: {status, value, quote}}}`. Cover all 6 categories, missing amount or ID, relative dates, two amounts in one narrative, a currency other than CAD mentioned, contradictory phrasing, and service requests. Add `eval/datasets/intake_v1/README.md` with version notes ("never edit in place; create intake_v2").
- [ ] T053 [US2] Implement the intake evaluation in `src/complaint_assistant/evaluation/intake_eval.py`: run `extract` per case and score each field as correct, `MISSED_FIELD`, `WRONG_VALUE` or `INVENTED_VALUE` (a value whose quote is not in the narrative, or a value where MISSING was expected). Write `eval/results/<UTC-timestamp>-intake/cases.jsonl` and `metrics.json` (`field_accuracy`, `invented_count`, failures by category), and pass when `field_accuracy ≥ 0.90 and invented_count == 0` (SC-011).
- [ ] T054 [US2] Add `eval run --suite intake [--dataset eval/datasets/intake_v1] [--llm fake|anthropic]` to `src/complaint_assistant/cli.py` (exit 0 on pass, otherwise 1), and add `eval/run_eval.py` as a thin wrapper that calls the same function
- [ ] T055 [US2] Wire `intake ingest-seeded` into `db reset` in `src/complaint_assistant/cli.py`, then regenerate `sql/queries/*.expected.json` (queries 01, 02, 06 and 07 change once triage has run) and re-run T034

**Checkpoint**: US2 is functional and independently testable. **Sprint 1 DoD reached**: the intake prototype is evaluated on versioned examples with failure categories.

---

## Phase 4: User Story 1 - Evidence-separated case summary (Priority: P1)

**Goal**: For a claimed complaint, gather verified facts for the complaint's customer only,
retrieve cited policy passages, detect missing, contradictory, name-only and foreign-account
issues, and present the four labelled sections. Halt safely when dependencies fail. Includes the
audited field reveal. Covers FR-001, FR-006 to FR-015b, FR-028.

**Independent Test**: Quickstart S1, S5 to S8 and S14. For `CMP-2026-00042`, the summary shows
`TXN-000311` (fee) and `TXN-000312` (deposit 13:15) as verified facts, `POL-FEE-001` §4.2 as
policy evidence, and a CONTRADICTORY issue for the "deposited the same morning" claim.

### Tests for User Story 1 (write first; must fail)

- [ ] T056 [P] [US1] Write `tests/unit/test_evidence.py`:
  - The required-evidence map per category, as in data-model.md § Required evidence
  - Fees with no deposit within ±1 day → MISSING
  - Deposit posted after the fee while the narrative says "same morning" → CONTRADICTORY with both IDs in `related_ids`
  - A narrative account not owned by the customer → FOREIGN_ACCOUNT and the account is not fetched
  - A match on surname only → NAME_ONLY_MATCH and the record is not used
  - Zero policy hits → NO_POLICY_FOUND
- [ ] T057 [P] [US1] Write `tests/integration/test_investigation_summary.py`:
  - S1: `CMP-2026-00042` summary sections are populated as in the Independent Test, and every `VerifiedFact` has `source_table` and `source_id`
  - S6: `CMP-2026-00090` and `CMP-2026-00091` summaries share no `source_id`
  - S7: `CMP-2026-00095` has a FOREIGN_ACCOUNT issue
  - S8: with the FTS table dropped, status → FLAGGED_FOR_ANALYST, no recommendation, a `halted_reason` is set and `WORKFLOW_HALTED` is audited
  - The original narrative is returned byte-identical
- [ ] T058 [P] [US1] Write `tests/contract/test_api_summary.py` (`POST /investigate` and `GET /summary` response shapes per contracts/http-api.md; investigating from a non-allowed status → 409 `INVALID_STATE`; a non-assigned analyst → 404) and `tests/contract/test_api_reveal.py` (S14: the assigned analyst gets the value with `Cache-Control: no-store` and a `FIELD_REVEALED` audit row whose `reason` is set and whose evidence and reason never contain the value; a reason shorter than 10 characters → 422; a Supervisor or Delivery Reviewer → 403 and `ACCESS_DENIED`; an unknown field → 422)

### Implementation for User Story 1

- [ ] T059 [P] [US1] Implement `src/complaint_assistant/domain/evidence.py`: `REQUIRED_EVIDENCE: dict[Category, list[Requirement]]` per data-model.md, `check_evidence(category, intake_fields, facts, narrative_claims, policy_hits) -> list[EvidenceIssue]`, and `detect_contradictions` (narrative amount vs record amount; claimed deposit time vs posted time)
- [ ] T060 [US1] Implement fact gathering in `src/complaint_assistant/workflow/facts.py`. `gather_facts(conn, complaint, intake_fields) -> (list[VerifiedFact], list[EvidenceIssue])` uses only the repositories from T014 with `complaint.customer_id`, plus linked accounts and transactions, and the transactions within ±1 day of the extracted or linked transaction date. It also gathers prior fee reversals in the last 12 months, prior complaints and service requests. `fact_id = f"{table}:{pk}:{field}"`, and values are masked with `masking.py`. An account referenced in the narrative but not owned by the customer produces FOREIGN_ACCOUNT and is not fetched. Each repository read is audited as `DATA_ACCESS` with the record IDs.
- [ ] T061 [US1] Implement policy query building in `src/complaint_assistant/workflow/policy_lookup.py`: `build_query(category, intake_fields) -> str` (category keywords plus extracted key terms) and `lookup(conn, query, user) -> list[PolicyEvidence]` calling `policy_search.search(..., allowed_labels=user.allowed_access_labels, k=3)`, with NO_POLICY_FOUND when nothing comes back
- [ ] T062 [US1] Implement the investigation workflow core in `src/complaint_assistant/workflow/investigation.py`: `investigate(conn, complaint_id, user, *, llm, clock) -> InvestigationResult`. It:
  - Checks `can_access` (assigned analyst only) and that the status is in {TRIAGED, NEEDS_INFORMATION, FLAGGED_FOR_ANALYST}, otherwise raises `InvalidState`
  - Moves the status to INVESTIGATING
  - Gathers facts, looks up policy and checks evidence
  - Builds `CaseSummary`, with `generated_analysis=None` until T074
  - Records `timings_ms` per step and logs `step` and `duration_ms`
  - On `RetrievalUnavailable`, `sqlite3.OperationalError` or `LlmUnavailable`: change_status to FLAGGED_FOR_ANALYST, audit `WORKFLOW_HALTED` with the reason, and return `recommendation=None` with `halted_reason`

  Also `build_summary(conn, complaint_id, user)`, which rebuilds the deterministic sections and attaches `analysis_text` from the latest recommendation if one exists, plus human decisions from review rows.
- [ ] T063 [US1] Implement the field reveal in `src/complaint_assistant/workflow/reveal.py`: `reveal(conn, complaint_id, field, reason, user)`, with field ∈ {`account_number`, `card_number`, `email`, `phone`, `birth_date`}, `len(reason.strip()) ≥ 10`, and the user being the assigned analyst. It returns the raw value and audits `FIELD_REVEALED` with the field name and reason only.
- [ ] T064 [US1] Implement the routes in `src/complaint_assistant/api/routes/investigation.py` (`POST /complaints/{id}/investigate`, `GET /complaints/{id}/summary`) and `src/complaint_assistant/api/routes/reveal.py` (`POST /complaints/{id}/reveal`, setting the `Cache-Control: no-store` response header)
- [ ] T065 [P] [US1] Create `src/complaint_assistant/api/templates/case.html` for `GET /ui/complaints/{id}`, with four visually distinct, labelled sections ("Verified facts" with a source per row; "Retrieved policy evidence" with citation and highlighted excerpt; "System-generated analysis" with a "System-generated" badge; "Human decisions"), plus an issues panel, the original narrative in a blockquote, intake fields with quoted spans, and a "Reveal" button per masked field that prompts for a reason

**Checkpoint**: US1 and US2 both work independently. An analyst can claim a complaint and see a sourced, four-section summary.

---

## Phase 5: User Story 3 - Advisory recommendation and next action (Priority: P3)

**Goal**: Draft an advisory recommendation from a masked evidence bundle, validate every
citation in code, keep versions, and draft missing-information requests. Covers FR-019 to
FR-023 and FR-015b.

**Independent Test**: For `CMP-2026-00042`, `POST /investigate` returns a recommendation
labelled "Advisory" with `proposed_action=REQUEST_MORE_INFORMATION`, cited IDs that all exist in
the summary, unknowns, and a confidence statement. `fake_llm.calls` contains no unmasked PII.

### Tests for User Story 3 (write first; must fail)

- [ ] T066 [P] [US3] Write `tests/unit/test_recommendation_validation.py`:
  - A cited ID not in the bundle → rejected and `UNCITED_POLICY_CLAIM` audited; status FLAGGED_FOR_ANALYST
  - A required MISSING issue with an LLM-proposed `PROPOSE_FEE_REVERSAL` → overridden to `REQUEST_MORE_INFORMATION`, with the override recorded
  - NO_POLICY_FOUND with non-empty `cited_chunk_ids` → rejected
  - `LlmRefusal` → FLAGGED_FOR_ANALYST with reason `REFUSAL`
  - `is_sensitive` is true exactly for `SENSITIVE_ACTIONS`
- [ ] T067 [P] [US3] Write `tests/contract/test_api_recommendations.py`:
  - `GET /recommendations` returns versions newest first
  - An analyst `POST` creates version n+1 and keeps version n unchanged
  - A `POST` citing an unknown ID → 422
  - The response has `label: "Advisory"` and `confidence_statement`
  - `POST /drafts {"kind":"MISSING_INFO_REQUEST"}` returns a body listing exactly the MISSING items, with status `DRAFT_AWAITING_ANALYST`
- [ ] T068 [P] [US3] Write `tests/integration/test_no_pii_to_llm.py`: run `investigate` and the missing-info draft on every scenario complaint with `FakeLlmClient`, and assert `contains_unmasked_pii` is false for every recorded call input and every draft body (SC-012)

### Implementation for User Story 3

- [ ] T069 [P] [US3] Implement `src/complaint_assistant/db/repositories/recommendations.py`: `insert_version(...)` (next version = max + 1; columns per data-model.md plus `analysis_text`), `list_versions(complaint_id)` newest first, and `latest(complaint_id)`; never UPDATE existing rows. `recommendation_id` format is `REC-NNNNN`.
- [ ] T070 [US3] Implement the bundle builder in `src/complaint_assistant/workflow/bundle.py`: `build_bundle(summary, masked_narrative) -> EvidenceBundle`, accepting only `Masked*` types and including fact IDs and labels with masked values, chunk IDs with section and text, triage and issues
- [ ] T071 [US3] Implement `src/complaint_assistant/workflow/recommendation.py`:
  - `recommend(conn, complaint, summary, *, llm, actor)` calls `llm.analyze_and_recommend`, then post-validates per contracts/llm-outputs.md § Output 2 rules 1 to 3
  - On validation failure: FLAGGED_FOR_ANALYST and audit `UNCITED_POLICY_CLAIM`
  - On success: insert the version, change_status to RECOMMENDATION_DRAFTED, and audit `RECOMMENDATION_CREATED`
  - `analyst_edit(conn, complaint_id, body_in, user)` validates cited IDs against the current summary (422 otherwise), inserts a new version, and re-runs the routing check from T080 once that exists
- [ ] T072 [US3] Implement the missing-information draft in `src/complaint_assistant/workflow/drafts.py`: `draft_missing_info(conn, complaint_id, user, *, llm)` builds a bundle with only MISSING issues and calls `llm.draft_response(kind=MISSING_INFO_REQUEST)`. If `contains_unmasked_pii(body)`, it rejects the draft and audits it. It inserts a `response_draft` row (`DRF-NNNNN`) and audits `DRAFT_CREATED`. Nothing is ever sent.
- [ ] T073 [US3] Implement the routes in `src/complaint_assistant/api/routes/recommendations.py` (`GET` and `POST /complaints/{id}/recommendations`) and `src/complaint_assistant/api/routes/drafts.py` (`POST /complaints/{id}/drafts`, supporting `MISSING_INFO_REQUEST` in this phase)
- [ ] T074 [US3] Extend `investigate` in `src/complaint_assistant/workflow/investigation.py`: after the summary, build the bundle, call `recommend`, and attach `generated_analysis` (label "System-generated", text plus cited IDs) to the returned summary. A required MISSING issue moves the status to NEEDS_INFORMATION after the recommendation is stored.
- [ ] T075 [P] [US3] Update `src/complaint_assistant/api/templates/case.html`: an "Advisory" recommendation panel with the proposed action, body, cited facts and chunks linked to their sections, unknowns, the confidence statement, the version history, an "Edit" form (creates a new version) and a "Draft missing-information request" button

**Checkpoint**: US1 to US3 work. Recommendations are advisory, cited, versioned, and never built from unmasked data.

---

## Phase 6: User Story 4 - Supervisor review gate (Priority: P4)

**Goal**: Route sensitive or High/Critical cases to Supervisor review with business-hour due
times. Block finalization until a decision is made. Deny self-approval. Show overdue reviews
first, with no automatic escalation. Covers FR-024 to FR-027 and FR-026a.

**Independent Test**: Quickstart S2 to S4 and S15. `CMP-2026-00481` investigated → AWAITING_REVIEW
with `due_at` 1 business day later. The Supervisor approves → APPROVED. The requester attempting
to decide → 409 `SELF_APPROVAL_DENIED`.

### Tests for User Story 4 (write first; must fail)

- [ ] T076 [P] [US4] Write `tests/unit/test_business_time.py`. All times are America/Toronto:
  - Friday 16:45 + 60 min → Monday 09:45
  - Tuesday 08:00 + 60 → Tuesday 10:00
  - Saturday 12:00 + 60 → Monday 10:00
  - Wednesday 16:59 + 480 → Thursday 16:59
  - Tuesday 17:00 + 1 → Wednesday 09:01
  - The result is tz-aware
- [ ] T077 [P] [US4] Write `tests/integration/test_review_gate.py`:
  - A sensitive action, or HIGH/CRITICAL urgency → review created with `urgency_at_request` and `due_at` (CRITICAL +60 business min, HIGH +480, otherwise NULL)
  - Draft OUTCOME_RESPONSE or close while AWAITING_REVIEW → `InvalidState`
  - APPROVED → status APPROVED, with a HumanDecision in the summary
  - REJECTED → INVESTIGATING
  - CHANGES_REQUESTED → RECOMMENDATION_DRAFTED (new analyst version required)
  - A missing reason on reject or changes → error
  - Decider == requester, decider role ≠ SUPERVISOR, or actor `SYSTEM` → `SelfApprovalDenied` and `ACCESS_DENIED` audited
  - With `SimulatedClock` past `due_at`: `is_overdue` is true and status and decision are unchanged (no auto-action)
- [ ] T078 [P] [US4] Write `tests/contract/test_api_reviews.py`: `GET /reviews?decision=pending` ordering (overdue first, then `due_at` ascending with NULLs last, then `requested_at`) and fields `{review_id, complaint_id, urgency_at_request, requested_at, due_at, is_overdue, proposed_action}`; `POST /reviews/{id}/decision` shapes and 409/403 errors per contracts/http-api.md; S15 end to end (Friday 16:45 Critical; read at Monday 09:44 → not overdue, 09:46 → overdue and listed first)

### Implementation for User Story 4

- [ ] T079 [US4] Add `add_business_time(start, minutes, tz=ZoneInfo("America/Toronto")) -> datetime` to `src/complaint_assistant/domain/business_time.py`: business hours are Monday to Friday 09:00–17:00 with no holidays; a start outside hours rolls forward to the next opening; minutes are consumed only inside hours
- [ ] T080 [US4] Implement `src/complaint_assistant/db/repositories/reviews.py` (`insert_review` with `REV-NNNNN`, `get_review`, `decide` as a conditional UPDATE `WHERE decision IS NULL`, `list_pending()`) and `src/complaint_assistant/workflow/review.py`:
  - `needs_review(rec, urgency) = rec.is_sensitive or urgency in {HIGH, CRITICAL}`
  - `request_review(conn, complaint_id, rec, user, clock)`: `due_at` per T079; change_status to AWAITING_REVIEW; audit `REVIEW_REQUESTED`
  - `decide(conn, review_id, decision, reason, user, clock)`: enforce SUPERVISOR, not the requester, not `SYSTEM` or `LLM:*`, and a reason unless APPROVED; apply the transitions from T077; audit `REVIEW_DECIDED`
  - `pending_queue(conn, clock)`: computes `is_overdue = decision is None and due_at and clock.now() > due_at` and sorts per T078
  - Routing after a recommendation: needs_review → `request_review`, otherwise READY_FOR_RESPONSE
- [ ] T081 [US4] Wire routing into `src/complaint_assistant/workflow/investigation.py` and `workflow/recommendation.py.analyst_edit` (call the T080 routing after each new recommendation version). Return `review_id` in the investigate response.
- [ ] T082 [US4] Implement `src/complaint_assistant/api/routes/reviews.py`: `POST /complaints/{id}/reviews` (A), `GET /reviews?decision=pending` (S, R), `POST /reviews/{id}/decision` (S), mapping `SelfApprovalDenied` → 409 `SELF_APPROVAL_DENIED`
- [ ] T083 [P] [US4] Create `src/complaint_assistant/api/templates/reviews.html` (`GET /ui/reviews`: pending queue with an "Overdue" badge and due time) and `review.html` (`GET /ui/reviews/{id}`: the four-section summary, proposed action, confidence statement, and Approve / Reject / Request changes buttons, with a required reason field for the last two)

**Checkpoint**: US1 to US4 work. No sensitive outcome can be finalized without a recorded Supervisor decision.

---

## Phase 7: User Story 5 - Status and audit history (Priority: P5)

**Goal**: A time-ordered, append-only history per case, viewable by authorized roles, with edit
attempts refused and audited. Covers FR-030 to FR-032.

**Independent Test**: Quickstart S10. Walk `CMP-2026-00042` from capture to approval, then
`GET /complaints/CMP-2026-00042/history` shows every step in order with actor and time.
`DELETE /api/v1/audit/1` → 405 plus a new `AUDIT_EDIT_REFUSED` event.

- [ ] T084 [P] [US5] Write `tests/contract/test_api_history.py`: the history after the S1 to S3 flow contains, in order, `INTAKE_EXTRACTED`, `TRIAGE`, `STATUS_CHANGED`, `CLAIMED`, `DATA_ACCESS`, …, `RECOMMENDATION_CREATED`, `REVIEW_REQUESTED`, `REVIEW_DECIDED`, each with actor and `occurred_at`; `PUT`/`PATCH`/`DELETE /audit/{id}` → 405 and `AUDIT_EDIT_REFUSED` audited; an unassigned analyst → 404
- [ ] T085 [P] [US5] Write `tests/integration/test_audit_coverage.py`: run the full scenario flow and assert that every service function call in the flow produced at least one audit row (count the expected actions per step); used for SC-009
- [ ] T086 [US5] Implement `src/complaint_assistant/db/repositories/audit.py`: `history(complaint_id)` returns `{status_history, audit_events}` ordered by time, then ID
- [ ] T087 [US5] Implement `src/complaint_assistant/api/routes/history.py`: `GET /complaints/{id}/history` (A, S, R with `can_access`) and an `api_route("/audit/{event_id}", methods=["PUT","PATCH","DELETE"])` that always returns 405 after writing `AUDIT_EDIT_REFUSED`
- [ ] T088 [P] [US5] Add a "Status and history" tab to `src/complaint_assistant/api/templates/case.html`: a status timeline plus an audit table (time, actor, action, outcome, reason), read-only

**Checkpoint**: Every case has a complete, tamper-resistant history.

---

## Phase 8: User Story 6 - Draft customer response (Priority: P6)

**Goal**: Draft the outcome response only after approval, or when no approval is needed. The
analyst edits and sends it outside the system, then closes the case. Covers FR-029.

**Independent Test**: Quickstart S9. Requesting an OUTCOME_RESPONSE draft on an AWAITING_REVIEW
case → 409 "decision not yet approved". After approval, the draft reflects only the approved
decision, contains no unmasked PII, and has status `DRAFT_AWAITING_ANALYST`. Closing with
`response_sent_confirmation: true` → CLOSED.

- [ ] T089 [P] [US6] Write `tests/contract/test_api_drafts_outcome.py`: an OUTCOME_RESPONSE before approval → 409 `INVALID_STATE` with message "decision not yet approved"; after APPROVED or READY_FOR_RESPONSE → 200, the body mentions the approved `proposed_action`, `contains_unmasked_pii` is false, the status moves to RESPONSE_DRAFTED and `based_on_review_id` is set when a review exists; `POST /close` without confirmation → 422; with confirmation from RESPONSE_DRAFTED → CLOSED; from any other status → 409
- [ ] T090 [US6] Add `draft_outcome(conn, complaint_id, user, *, llm)` to `src/complaint_assistant/workflow/drafts.py`: allowed only in {APPROVED, READY_FOR_RESPONSE}; the bundle has the approved decision and masked facts only; PII check; insert `response_draft` with kind `OUTCOME_RESPONSE` and `based_on_review_id`; change_status to RESPONSE_DRAFTED; audit `DRAFT_CREATED`. Also `close(conn, complaint_id, confirmed, user)`, which requires `confirmed is True` and status RESPONSE_DRAFTED, changes status to CLOSED and audits it.
- [ ] T091 [US6] Extend `src/complaint_assistant/api/routes/drafts.py` with `kind=OUTCOME_RESPONSE`, and add `POST /complaints/{id}/close` (A)
- [ ] T092 [P] [US6] Add a "Draft response" panel to `src/complaint_assistant/api/templates/case.html`: an editable textarea, a "Copy" button, a "Mark as sent and close" button, and a visible notice "The assistant never sends messages to customers"

**Checkpoint**: All six user stories work independently and end to end.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T093 Author `eval/datasets/v1/cases.jsonl` with 100 synthetic investigation cases: `{case_id, complaint_payload, linked_records, expected: {kind, category|ambiguous, urgency, urgency_rule, must_include_fact_ids, must_not_include_ids, expected_issue_kinds, expected_action_family, needs_review}}`. Include all scenario types from T016 and boundary amounts. Add `eval/datasets/v1/README.md` (versioning rule and failure categories from research R12).
- [ ] T094 Implement `src/complaint_assistant/evaluation/investigation_eval.py` and `metrics.py`: load each case into a temp DB, capture, claim as `USR-0001`, investigate, then auto-approve via `USR-0101` where a review is needed (eval only; recorded as a human actor in the eval DB). Compute SC-001, SC-002, SC-003, SC-005, SC-006 (count of finalized sensitive outcomes without APPROVED and of unauthorized reads), SC-007, SC-008 (p95 of `timings_ms` total), SC-009 (audit coverage via the T085 helper), SC-012 and SC-013 (simulated clock), plus failure categories from research R12. Write `eval/results/<UTC>-investigation/{cases.jsonl,metrics.json,review.csv}`, where `review.csv` holds blank columns for the reviewer-marked SC-004 and SC-010.
- [ ] T095 Add `eval run --suite investigation [--dataset eval/datasets/v1] [--llm fake|anthropic] [--clock simulated]` to `src/complaint_assistant/cli.py` and `investigate CMP-… --as USR-…` (prints the CaseSummary JSON) per contracts/cli.md
- [ ] T096 [P] Add `tests/unit/test_sql_safety.py`: scan `src/complaint_assistant/db/**/*.py` and `workflow/**/*.py` with `ast` and fail if any `execute`/`executemany` call receives an f-string, a `%`-formatted string or `.format(...)` (Constitution VII)
- [ ] T097 [P] Update `README.md` and `docs/sql-rag-decision-matrix.md` to match the implemented behavior. Add `docs/evaluation.md`, which explains how to run both eval suites, what each metric maps to (SC-xxx), and the cost note for `--llm anthropic`.
- [ ] T098 Run `uv run ruff check . && uv run ruff format --check . && uv run pytest`, and fix all findings
- [ ] T099 Execute every step and scenario (S0 to S15) in `specs/001-complaint-investigation-assistant/quickstart.md` against a fresh `db reset` with `LLM_PROVIDER=fake`, and record any deviations in `specs/001-complaint-investigation-assistant/alignment_notes.md`
- [ ] T100 Update `HANDOFF.md` (current state, how to run, traps found during implementation) and tick the `docs/sprint-1-backlog.md` items that are now demonstrable

---

## Dependencies & Execution Order

### Phase dependencies

- **Phase 1 Setup**: no dependencies.
- **Phase 2 Foundational**: depends on Setup. **Blocks all stories.** Within it: T008 → T009 →
  (T014, T015) → T021 → T022 → T023/T025; T019 → T020; T027 → T028/T029; T031 → T032 →
  T033 to T035.
- **Phase 3 US2**: depends on Foundational. Built first: it is the MVP and Sprint 1 DoD.
- **Phase 4 US1**: depends on Foundational and **US2** (category, intake fields and claim/access
  from T045 to T048).
- **Phase 5 US3**: depends on US1 (summary and bundle inputs).
- **Phase 6 US4**: depends on US3 (recommendations to review). T079 can start any time after
  T013.
- **Phase 7 US5**: depends only on Foundational for the endpoint. Its full-flow tests (T084,
  T085) need US2 to US4.
- **Phase 8 US6**: depends on US4 (APPROVED state) and T072 (draft infrastructure).
- **Phase 9 Polish**: depends on all stories.

### Story dependency graph

```text
Setup → Foundational ─┬─► US2 (intake/triage/queue) ─► US1 (summary) ─► US3 (recommendation) ─► US4 (review) ─► US6 (drafts)
                      └─► US5 (history endpoint) ············ full-flow tests after US4 ·················┘
                                                                                                         └─► Polish
```

### Within each story

Tests first (they must fail), then repositories and domain logic, then workflow services, then
routes, then templates. Commit after each task or logical group, with the task ID in the
commit message (e.g. `T043 urgency rules`).

---

## Parallel Execution Examples

**Phase 2** (after T008 and T009):
```text
T010 domain/models.py   |  T011 domain/masking.py  |  T013 domain/business_time.py (Clock)
T016 scenarios.json     |  T017 generate_seed.py   |  T018 data/policies/*.md
T024 sql/queries/*      |  T026 decision matrix    |  T028 fake_client.py  |  T030 prompts/*.md
```

**US2 tests** (all different files):
```text
T036 test_urgency.py | T037 test_extraction.py | T038 test_classification.py
T039 test_intake_pipeline.py | T040 test_api_queue.py | T041 test_api_intake.py
```
**US2 implementation**: T042 taxonomy.py ∥ T043 urgency.py ∥ T046 repositories/intake.py ∥
T051 templates ∥ T052 intake_v1 dataset, then T044 → T045 → T047 → T048 → T049/T050 → T053 →
T054 → T055.

**US1**: T056 ∥ T057 ∥ T058 (tests), then T059 ∥ T065, then T060 → T061 → T062 → T063 → T064.

**US3**: T066 ∥ T067 ∥ T068, then T069 ∥ T075, then T070 → T071 → T072 → T073 → T074.

**US4**: T076 ∥ T077 ∥ T078 ∥ T083, then T079 → T080 → T081 → T082.

**US5**: T084 ∥ T085 ∥ T088, then T086 → T087.

**US6**: T089 ∥ T092, then T090 → T091.


---

## Implementation Strategy

### MVP first (Sprint 1 Definition of Done)

1. Phase 1 Setup, then Phase 2 Foundational. That gives the schema, seed data, query pack,
   setup CLI and decision matrix.
2. Phase 3 US2 gives the intake prototype with a versioned eval, triage and the queue.
3. **Stop and validate**: `db reset`, `db validate`, `queries run --check`,
   `eval run --suite intake`, and `pytest`. Demo the queue and the intake fields for Jordan Lee
   and Maya Chen.

### Incremental delivery

4. US1, the four-section summary: demo S1, S6, S7 and S8.
5. US3, advisory recommendations: demo citation validation and versions.
6. US4, the review gate: demo S2 to S4 and S15.
7. US5, history; then US6, drafts and closure.
8. Polish: the 100-case investigation eval and the full quickstart run.

Each story adds value without breaking the previous ones. Run the full `pytest` suite at every
checkpoint.
