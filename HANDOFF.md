# Handoff — Banking Complaint Investigation Assistant

_Last updated: 2026-11-09_

## 1. What this project is

An FDM Sprint 1 training exercise: a guided digital assistant for a fictional bank's complaint
analysts. Complaint handling today needs repeated manual checks across structured records and
policy documents, so it is slow, inconsistent and hard to audit. The assistant gathers exact facts
from records, retrieves cited policy passages, flags missing information, drafts an advisory
recommendation and routes sensitive decisions to a human Supervisor. It supports analysts; it
never makes final high-risk decisions or contacts customers. All data is synthetic.

## 2. Current state

- **Done**: Constitution v1.0.0 (`.specify/memory/constitution.md`) and the feature spec
  `specs/001-complaint-investigation-assistant/spec.md` (6 user stories, FR-001–FR-033,
  SC-001–SC-010). Quality checklist passes. No open clarification markers.
- **Done (plan)**: `specs/001-…/plan.md`, `research.md` (decisions R1–R12 + SQL/RAG matrix),
  `data-model.md` (tables, state machine, urgency/evidence rules), `contracts/` (HTTP API, CLI,
  LLM outputs), `quickstart.md` (setup + scenarios S1–S10 + eval). Constitution check: PASS.
- **Done (clarify, 2026-10-19)**: 4 clarifications (CL-003…CL-006) integrated into spec
  (FR-005a/b, FR-015a/b, FR-026a, FR-034–036, SC-011–013). Supporting docs in `specs/001-…/`:
  `clarification_log.md`, `alignment_notes.md`, `personas.md`, `current_state_journey.md`,
  `assisted_journey.md`. Coach task (US-001/US-002 backlog) in `docs/business-problem-summary.md`
  and `docs/sprint-1-backlog.md`.
- **Plan refreshed (2026-10-19)** for CL-003…CL-006: research R13–R16, intake_extraction table,
  queue/claim/reassign/reveal endpoints, review due times, quickstart S0, S11–S15.
- **Done (tasks, 2026-10-19)**: `specs/001-…/tasks.md` — 100 tasks (T001–T100), tests included
  (Constitution VIII). Build order: Setup → Foundational → US2 → US1 → US3 → US4 → US5 → US6.
- **Done (ERD, 2026-10-20)**: `specs/001-…/erd.png` (+ `erd.svg` source) — simple crow's-foot ERD
  of the 16 persisted tables in `data-model.md` (key columns only, not every field). Drawn by a
  throwaway script; if `data-model.md` changes, the ERD must be redrawn by hand or regenerated.
- **Done (study guide, 2026-10-23)**: `docs/sql-study-guide.md` — trainee study notes + solved
  MySQL 8 queries for the 16 exercise questions (Basic 1–8, Join 1–4, Advanced 1–4). Written by a
  writer agent, approved by a critic agent after 2 rounds. **Queries never run against a DB.**
  The exercise DB (MySQL, `priority`, `date_closed`, `new_status`, `history_id`) differs from
  `data-model.md`; the guide flags assumed names (`full_name`, `product_type`, `complaint_account`,
  `changed_at`) in a "check yours" box.
- **Done (Exercise 2.4.1 Python analysis, 2026-10-26)**: `deliverables/complaint_analysis/` —
  `complaint_analysis.py` (~215 lines, plain student style: a few simple functions
  `read_csv` / `count_missing` / `clean_rows` / `make_db` / `run_queries` / `write_csv` /
  `write_summary` / `main`, f-strings, no classes, type hints, docstrings or logging. The user
  rejected both the polished version and a flat no-function script; keep it at this level):
  csv load + validation → `sqlite3` builds `output/complaints.db` → raw SQL via SQLAlchemy
  `text()` → `output/complaint_analysis_output.csv` + `output/complaint_analysis_summary.md`.
  `output/failure_test_results.md` is **hand-written** from real runs of 4 cases (missing file,
  missing column, xlsx-as-csv, incomplete rows; fixtures `data/test_*.csv`).
  **Run on the real course extract** (120 complaints, 0 skipped; Mortgage Servicing highest at
  25.8%; 34 closed, mean 10.1 / median 9 days) — figures match an independent recount from the
  original workbook. `complaint_analysis_requirements.md` and the 2.2.2 metric definitions are
  still not in the repo. Not committed; PR not opened.
- **2.4.1 restart (2026-10-26)**: the user is starting the exercise over and writing it themselves
  in the empty `deliverables/complaint_analysis/complaint_analysis_2.py`.
  `docs/exercise-2-4-1-explained.md` is a plain-English explanation of the PDF
  (`exercices/Exercise_2_4_1_Python_Analysis.pdf`): inputs, the 4 steps, deliverables, submission
  and open questions. Key reading: the PDF puts DB access in 2.4.2, so 2.4.1 is about file
  handling and validation, with sqlite3 optional.
- **Learning aid (2026-10-27)**: `layered-architecture-demo/` is a standalone teaching app,
  **not a course deliverable**, so it does not follow the plain-draft style rule. It shows the
  Presentation → Business → Persistence → Database diagram using complaint rules (8-week FCA
  deadline, priority rules, duplicate check, supervisor sign-off to close HIGH). It has two front
  ends (`presentation/cli.py`, and `presentation/web.py` serving the browser UI
  `presentation/static/index.html`) that share one `business/complaint_service.py`. The UI animates
  each request's trace lines (sent back in every `/api/*` JSON response) across the 4 layers.
  Run `python3 main.py web` (port 8000) or `python3 main.py --trace demo` from that folder;
  the UI was API-tested with curl but **never viewed in a browser by Claude** (no Chrome here); tests are `python3 -m unittest -v` (10 pass).
  It uses stdlib only, and its `database/complaints.db` is gitignored. Not committed.
- **In progress (branch `sprint-2`, 2026-10-29)**: `app/` — FastAPI app on the course MySQL DB
  (`app/database/databaseManager.py` builds the engine from `app/secrets/.env.dev`; never read that
  file). The user is converting `app/models/models.py` from dataclasses to SQLAlchemy 2.0 ORM models
  **themselves** (guide, don't write, unless asked). `ComplaintStatusHistory` and `Employee` were
  written by Claude on request; `Customer`, `Account`, `Complaint` are the user's and still have
  errors (see Traps). `app/models/Enums.py` stays: `SqlEnum(..., values_callable=getValues)` wraps
  those enums. `complaintRepositories.py` still uses raw `text()` SQL; next it moves to
  `select(Model)` + `Session`. `app/tests/testModels.py` (unittest, 16 tests: per model load all rows, check an enum column's
  type, reject a wrong enum value) — run from `app/` with `python -m unittest tests.testModels -v`
  (venv active; `tests/` has no `__init__.py`, works as a namespace package). As of 2026-11-02:
  all 16 pass (every `SqlEnum` column now passes its column name, e.g. `"account_type"`; `Complaint` now has
  `channel` (`ComplaintChannel`) and `complaintText`). Not caught by tests: `Account.accountNumber` has
  `ForeignKey("customer.account_number")`, a column that does not exist (it is not a FK at all).
- **Exercise 3.1.2 service layer (started 2026-10-30)**: brief in `exercices/Exercise_3_1_2_Service_Layer.pdf`
  (deliverables: ComplaintService using repositories, fake repositories injectable, tests on status and
  creation rules, refactoring notes). Pattern agreed: repository and service are classes; the repository
  takes a `Session` in `__init__`, the service takes the repository in `__init__` (dependency injection).
  User warmed up with `CustomerRepository` (`app/repositories/customerRepositories.py`, works, verified on
  CUS001) and is writing `CustomerService` themselves. `.vscode/settings.json` points VS Code at `.venv`
  and adds `app` to `python.analysis.extraPaths` so imports resolve in the editor.
  Folder reference for the user: `documentation/projectStructure.md` (plus a visual artifact linked there).
  Later on 2026-10-30: `ComplaintRepository`/`ComplaintService` written by the user (category, status
  flow via `allowedStatusTransition` in `Enums.py`, analyst). `canMoveTo` was removed from `Enums.py` on
  purpose (the rule lives in `ComplaintService.isStatusAllowed`). Tests (unittest, not pytest; pytest is
  not installed although the brief mentions a Pytest module): `tests/testRepositories.py` (real DB,
  `setUp` opens a Session, `tearDown` rolls back; never commit there), `tests/testCustomerService.py`
  and `tests/testComplaintService.py` (fake repositories with a `committed` flag, no DB). 31 pass;
  DB verified unchanged after the run. `employeeService.py` is still a stub (imports a missing
  `employeeRepository`) and has no tests. Still missing in ComplaintService: analyst must exist and be
  an Analyst; write a `complaint_status_history` row on status change.
  2026-11-02 (Claude, on request): `ComplaintStatusHistoryRepository` (get by id, list by complaint
  ordered by `changedAt`, `addStatusHistory` via `session.add`, `commitChanges`) and
  `ComplaintStatusHistoryService` (class renamed to PascalCase; `getComplaintStatusHistory`,
  `getHistoryForComplaint`, `addComplaintStatusHistory`: `oldStatus=None` only allowed with `OPEN`,
  otherwise checks `allowedStatusTransition`; `changedBy` required; commits). Smoke-tested with a fake
  repo only at first. Later the same day it was wired in: `ComplaintService.__init__(complaintRepository,
  complaintStatusHistoryService)` and `updateComplaintStatus(complaintId, newStatus, changedBy, comments=None)`
  writes the history row after the status update. `tests/testComplaintService.py` got a fake history repo
  and 2 history tests (49 tests pass in total). Verified on the real DB (CMP001 OPEN→IN_PROGRESS) inside an
  outer transaction that was rolled back; DB unchanged. Both repos must get the **same Session** so the
  status change and the history row commit together.
  Also 2026-11-02 (Claude, on request): `CustomerRepository.addCustomer`, `ComplaintRepository.addComplaint`
  (both `session.add`, no commit), new `repositories/employeeRepository.py` (`EmployeeRepository`: get by id,
  get all, get by role, `addEmployee`, `commitChanges`) and `services/employeeService.py` filled in
  (`getAllEmployees`, `getEmployee`, `getEmployeesByRole`, `addEmployee` rejects duplicate ids, `isAnalyst`;
  the stub's `getAllComplaints`/`getComplaint` names were copy-paste and were renamed). Verified on the real
  DB inside a rolled-back session: addCustomer/addEmployee/getters/service errors work, DB unchanged.
  **`addComplaint` fails on the real DB** (see Traps); 31 existing tests still pass; no new unit tests yet.
- **Exercise 3.2.2 customer API (2026-11-02, written by the user with guidance)**: `app/dependencies.py`
  (`getSession` yields one Session per request; `getCustomerService`; add one `get...Service` per service,
  FastAPI caches `getSession` per request so services share it), `app/schemas/customerSchemas.py`
  (`CustomerResponse`, `CustomerEmailUpdate`, `CustomerCreateBody`), `app/api/customerRoutes.py`
  (`GET /customers/{id}` 200/404, `POST /customers/` 201/400/422 with id `CUS###` generated in
  `CustomerService.generateNewCustomerId` from `CustomerRepository.getLastCustomerId`, `PATCH
  /customers/{id}/email` 200/404/422). Verified with `TestClient` + `dependency_overrides[getSession]` on a
  rolled-back outer transaction: all 9 cases gave the expected codes, DB unchanged.
  **POST routes written by Claude on request (2026-11-02, committed per file on `sprint-2`)**:
  `POST /employees/` (`EmployeeService.createEmployee`, id `EMP###`; `addEmployee` in the service was
  replaced by it), `POST /complaints/` (`ComplaintService.createComplaint`: id `CMP###`, status OPEN, writes
  the first history row `None → OPEN` with `changedBy = assignedAnalystId`, so `assignedAnalystId` is
  required in the body), `POST /complaintStatusHistory/` (goes through `updateComplaintStatus`, which now
  returns the history row, so a history row never exists without the status changing; 404 unknown
  complaint, 400 bad transition). Unknown customer/analyst/employee ids are caught as SQLAlchemy
  `IntegrityError` in the route → 400. Schemas: `schemas/complaintSchemas.py`, `employeeSchemas.py`,
  `complaintStatusHistorySchemas.py`. `dependencies.py` has all 4 `get...Service` functions.
  `api/EmployeeRoute.py` renamed to `api/employeeRoutes.py` (prefix now `/employees`). Also
  `PATCH /employees/{employeeId}/email` (`EmployeeRepository.updateEmployeeEmail`, `EmployeeService.editEmployeeEmail`,
  schema `EmployeeEmailUpdate`), built like the customer one; verified 200/404/422 with rollback. 15 TestClient
  cases verified with rollback; 53 unit tests pass (4 new `createComplaint` tests). `GET /complaints/` and
  `GET /employees/` now list everything through the services. `getAllComplaints`/`getAllEmployees`
  return `[]` on an empty table (REST: 200 with `[]`, not 404); no route uses `getConnection` anymore. Not done: GET
  complaint, GET customer complaint history, PATCH status route (brief 3.2.2), "analyst must have the
  Analyst role" rule (`EmployeeService.isAnalyst` exists but isn't called), employee service tests.
  (The 400s above were replaced by the error catalog codes in 3.3.2, see next bullet.)
- **Exercise 3.3.1 transactions: NOT done.** `ComplaintStatusHistoryService.addComplaintStatusHistory` still
  commits by itself and nothing calls `session.rollback()` explicitly (the Session closing at the end of the
  request discards unsaved work). Brief: `exercices/Exercise_3_3_1_Transactions.pdf`; `transaction_scenarios.md`
  is not in the repo.
- **Exercise 3.3.2 errors + logging (2026-11-02, Claude on request, not committed)**: inputs
  `specs/error_catalog.md`, `specs/logging_requirements.md`.
  - `app/errors.py`: `AppError(ValueError)` with class attributes `code`/`statusCode`; subclasses
    `CustomerNotFoundError` 404, `ComplaintNotFoundError` 404, `EmployeeNotFoundError` 404 and
    `StatusHistoryNotFoundError` 404 (last two not in the catalog), `InvalidStatusTransitionError` 409,
    `InvalidInputError` → `VALIDATION_ERROR` 422. Services raise these instead of `ValueError`.
  - `app/schemas/errorSchemas.py`: `ErrorResponse(code, message, correlationId)`, serialized as
    `correlation_id` (`serialization_alias`, needs `model_dump(by_alias=True)`).
  - `app/errorHandlers.py`: `errorResponse()` + handlers for `AppError`, Starlette `HTTPException`
    (404 `NOT_FOUND`, 405, 503 `DEPENDENCY_UNAVAILABLE`), `RequestValidationError` (422, lists field names only),
    `IntegrityError` (422), `OperationalError` (503 `DEPENDENCY_UNAVAILABLE`). Registered in `app/app.py`.
  - `app/correlationMiddleware.py`: reads `X-Correlation-ID` (new uuid4 if missing or > 64 chars), times the
    request, catches anything unhandled → 500 `INTERNAL_ERROR`, writes one log line per request, sets the
    response header. `app/loggingConfig.py`: `JsonFormatter` + `setupLogging()` (logger `complaintApi`).
  - Routes lost their `try/except ValueError`; only the two `except IntegrityError` blocks stay (clearer message).
  - `app/tests/testErrors.py`: 15 TestClient tests (real services + fake repos, no DB) — 68 tests pass in total.
  - `evidence/failure_matrix.csv` (12 scenarios) and `evidence/sample_logs.jsonl` were generated against the
    real DB with each request in a rolled-back transaction (counts 30/30 before and after); generator script was
    a throwaway in the session scratchpad, not in the repo. Checked: no narrative, `Traceback` or exception text.
    Regenerated after the customer check below was added, so its "customer on complaint create" row shows 404.
- **Exercises 3.4.1 unit + 3.4.2 integration tests (2026-11-02, Claude on request, not committed)**: pytest 9.2
  installed into `.venv` (no requirements file for `app/` yet). `app/pytest.ini` (`pythonpath = .`,
  `python_files = test*.py`, `--import-mode=importlib`). `app/tests/conftest.py`: `REVERSE_ORDER=1` reverses order.
  - Behaviour change: `ComplaintService.__init__` now takes a 3rd argument `customerService`; `createComplaint` calls
    `customerService.getCustomer` → `CustomerNotFoundError` (404) before inserting. `dependencies.py`,
    `tests/testComplaintService.py` and `tests/testErrors.py` updated.
  - `app/tests/unit/` (77 tests): `conftest.py` has the fake repos + domain/service fixtures; files
    `testComplaintStatusRules.py` (all 16 status pairs parametrized), `testComplaintCreation.py`, `testCustomerRules.py`,
    `testEmployeeRules.py`, `testErrorCatalog.py`.
  - `app/tests/integration/` (36 tests, real MySQL): `conftest.py` fixture `dbSession` = outer transaction +
    `create_savepoint` Session + seed `CUS900`/`EMP900`/`CMP900` OPEN/`CMP901` CLOSED, rolled back after each test;
    `client`, `clientWithDatabaseDown`, `readDb`. Guide: `app/tests/integration/test_setup.md`.
  - Evidence: `evidence/unit_test_plan.md`, `unit_test_report.txt`, `untested_risks.md`, `integration_test_report.txt`.
    Whole suite 183 passed twice + reversed; DB counts identical before/after (customer 11, employee 10, complaint 30,
    history 30). **Escalation indicators not done**: no such logic exists and `testing_requirements.md` /
    `integration_test_requirements.md` were never provided.
  - The evidence files still describe the earlier 183-test suite, before the change below.
- **No copied fake repositories (2026-11-05, Claude on request, not committed)**: the user does not want test classes
  that copy repository methods. Every service test now creates the real repository class on MySQL with made-up data.
  `tests/fakeData.py` owns `startTestTransaction`, `endTestTransaction` and `addFakeData` (`CUS900`, `EMP900`, `CMP900`
  OPEN, `CMP901` IN_PROGRESS, `CMP902` UNDER_REVIEW, `CMP903` CLOSED; next new ids are `CUS901`, `EMP901`, `CMP904`).
  Each test rolls back. "Was it saved?" = rollback, then read (`readSaved` fixture in `tests/unit/conftest.py`,
  `readSavedComplaint`/`readSavedEmail` in the older files), replacing the `committed` flags. Converted: `tests/unit/`,
  `testComplaintService.py`, `testCustomerService.py`, `testErrors.py` (now overrides only `getSession`). Forced cases
  replace one method on a real instance, e.g. `repo.getComplaints = lambda: []`. `BrokenCustomerService` in `testErrors.py`
  stays: it is a crash stand-in for the service, not a repository copy. Removed `testFirstComplaintInAnEmptyTableIsCmp001`:
  it needs a truly empty table and `CMP001` already exists; `generateNewComplaintId(None)` is still tested.
  Verified: 182 passed, also reversed; DB counts unchanged. With every `commitChanges` disabled, 14 tests fail; with
  `ComplaintRepository.updateStatus` renamed, 9 fail; with MySQL down, 112 skip (6 `testErrorCatalog` tests still run).
  **Open with the coach**: 3.4.1's Definition of Done says "Repository mocked/faked" and step 2 says "fake repository
  fixtures"; 3.1.2 says "Allow fake/test repositories". The user reads "fake" as fake data in a real repository instance,
  but `tests/unit` now hits MySQL, so it may not meet that wording. `evidence/unit_test_plan.md` and
  `unit_test_report.txt` still describe the old fakes and must be regenerated before resubmitting.
- **Git (2026-11-09)**: everything above is committed on `sprint-2` and pushed; PR #3 (`sprint-2` → `main`, a full
  catch-up since the start of Sprint 1) was merged on 2026-11-09 with a merge commit, so a later PR `sprint-2` → `main`
  shows only the new commits. The RAG work is committed on `sprint-2` too (user's choice: RAG is part of Sprint 2),
  local only until pushed. The GitHub repo was renamed to `Banking-complaint`;
  local `origin` may still use the old `exercise_1_3_1_and_2` URL (GitHub redirects). `.vscode/` stays uncommitted.
- **RAG pipeline in the app (2026-11-09, Claude on request, committed on `sprint-2`, works end to end)**:
  `app/RAG/app_modular_rag.py` is a copy of the user's working `Sprint 2/RAG-Test/app_modular_rag.py` (that project's
  `HANDOFF.md` explains every stage). Kept as one file and in snake_case **on purpose** (user: "copy as is now"; modules
  and camelCase come later). Every change is tagged `# App:`. Changes: reads the `.docx` policies instead of the
  Microsoft PDF (`PyDocxChunker` replaces `PyPdfChunker`/`LCPdfChunker`; only manifest rows with status `Approved`, so
  `KB-001-OLD` is skipped; paragraphs and tables read in order, table rows as `cell | cell`; each policy split on its
  own), `Chunk` has `source_id`/`title` (stored as Chroma metadata, shown in the context and sources), chunk ids hash
  `source_id + text`, policy prompt and test questions, paths relative to the file, collections `policies_py`/`policies_lc`.
  App-wide Chroma: `app/database/chromaManager.py` (`getChromaClient`, store in `app/database/chromaStore/`, gitignored;
  chunk cache `app/RAG/chunks/`, gitignored). Store is built fresh on the first real run.
  Tests: `app/tests/rag/testPolicyReading.py` (4 tests, no model, run in the normal suite, pass) and
  `testRagPipeline.py` (9 tests, `pytest.mark.rag`, real models + real Ollama, check each stage returns something, not
  answer quality); no fake Ollama (user's choice). **Verified 2026-11-09 with the real models (user approved the run)**:
  `pytest -m rag` 9 passed in 1 min 44 s (first run: 78 chunks, all embedded into the fresh store); funnel
  78 → 30 → 12 → 8 → 5; Python generator 17 s, LangChain generator 56 s. CLI question "Who must approve a compensation
  payment of CAD 1,000.01?" answered "supervisor approval [1]" citing BUL-2026-01 (correct), 31 s. Normal suite: 186
  pass + 9 deselected; pyright 0 errors on the 5 new files. After that run the token splitter was moved to load once
  (see Traps); chunks rebuilt with the fix are identical to the cached 78, but `pytest -m rag` was not rerun.
  Packages added to `.venv` (no `requirements.txt` for `app/` yet): chromadb 1.5.9, ollama 0.6.3, torch 2.15.0,
  transformers 5.22.1, sentence-transformers 6.2.0, rank-bm25 0.2.2, langchain-core/-community/-chroma/-ollama/
  -text-splitters (same versions as RAG-Test), python-docx 1.2.0, pypdf (now unused); no existing package changed.
- **Not started**: feature-001 code, SQL schema, seed data, query pack, Python setup
  utility, SQL/RAG decision matrix, evaluation set.
- Constitution + spec committed in `9274eea` on branch `user-stories-backlog`; plan artifacts
  are not yet committed.

## 3. How to run it

Exercise 2.4.1 analysis (system Python 3.14 has no SQLAlchemy; use the repo venv):

```bash
python3 -m venv .venv && .venv/bin/pip install -r deliverables/complaint_analysis/requirements.txt
cd deliverables/complaint_analysis
../../.venv/bin/python complaint_analysis.py [CSV_FILE] [OUT_DIR]   # defaults data/complaints.csv, output
```

FastAPI app (`app/`, needs `app/secrets/.env.dev` with `DB_USER`/`DB_HOST`/`DB_PORT`/`DB_NAME`):

```bash
cd app
../.venv/bin/uvicorn app:app --reload        # add --no-access-log to keep only the json log lines
../.venv/bin/python -m pytest                       # everything except RAG (186): unit, integration, older unittest files, policy reading
../.venv/bin/python -m pytest -m rag                # RAG pipeline (9): real models + Ollama running, slow, ASK the user before running
../.venv/bin/python -m RAG.app_modular_rag "question"   # ask the RAG one question (no question = check_generate, 6 LLM calls)
# RAG over HTTP (server running): start a job, then ask for it until status is done
curl -s -X POST localhost:8000/rag/questions -H 'Content-Type: application/json' -d '{"question": "Who must approve CAD 1,000.01?"}'
curl -s localhost:8000/rag/questions/<jobId>
../.venv/bin/python -m pytest tests/unit            # needs the course DB; skipped (not failed) if unreachable, except testErrorCatalog
../.venv/bin/python -m pytest tests/integration     # needs the course DB; skipped (not failed) if unreachable
```

Exit code 1 + `ERROR:` line on bad input; skipped rows print `WARNING:` and exit 0. Paths are
relative to the current directory, so run it from `deliverables/complaint_analysis/`. Feature 001 itself has nothing runnable yet. Spec Kit workflow commands (Claude Code slash commands):
`/speckit-clarify` → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`.
The active feature directory is recorded in `.specify/feature.json`.

## 4. Architecture and conventions

- `Requirements documents/` — the authoritative brief, domain guide and Sprint 1 Definition of
  Done. Read these first.
- `Prev User specs/` — the team's earlier hand-written work (specs.md, US-001/US-002 backlog,
  an old tasks.md). Reference only; superseded by `specs/001-…`.
- `specs/NNN-short-name/` — one directory per feature (sequential numbering).
- Complaint IDs: `CMP-YYYY-NNNNN`. Categories, urgency rules, roles and entities are fixed in the
  constitution's "Domain & Technical Constraints" section.

## 5. Decisions already made

- **Customer-facing online intake (US-002.1–3, ticket ID issuance) is a separate feature**, not
  part of 001. 001 starts from complaints already captured with an ID.
- **Phone transcription is deferred** to a later sprint; phone complaints are handled only if a
  written record/transcript exists.
- **Spec is technology-agnostic**: "SQL tool"/"RAG tool" from the old specs were rewritten as
  "approved structured records"/"approved policy documents"; technique choice belongs in the plan
  (Constitution Principle V says SQL for exact facts, RAG for policy).
- **"Out of scope on 2/100 claims"** applies only to irrelevant-data retrieval (SC-005);
  unauthorized access and self-approval are zero tolerance (SC-006).
- **No autonomous agent** for 001: the flow is fixed, so a code-controlled state machine is used
  (research R6). **SQLite FTS5/BM25** instead of embeddings for policy retrieval (R3).
  **`LLM_PROVIDER=fake`** must keep everything runnable offline and in tests.
- **Old tasks.md discarded** — it will be regenerated from the new spec.
- Urgency thresholds are project rules from the domain guide, not real bank policy.
- **2.4.1 row policy**: rows missing complaint_id/customer_id/category/status/created_date, with a
  non-ISO `created_date`, or a duplicate id are skipped (excluded everywhere). CLOSED rows without
  a `resolved_date` (or resolved before created) are kept but left out of resolution days. % uses
  rows used as the denominator.
- **2.4.1 style**: the user rejected an earlier, larger version (logging, dataclasses, built-in
  test runner, CLI flags) as "too AI-generated". Keep the script short and plain, no comments.

## 6. Next steps

**RAG (current work, in this order):**
1. Done: `pytest -m rag` passes (see section 2).
2. Done and committed on `sprint-2` (2026-11-09, not pushed): the RAG route, a polling job API. Files:
   `api/ragRoutes.py` (`POST /rag/questions` → 202 `{jobId, status: "loading", question}`; `GET /rag/questions/{jobId}`
   → `loading` / `done` with `result` / `failed` with `error`), `schemas/ragSchemas.py`, `services/ragService.py`
   (`RagService`: jobs in a dict in memory, a `ThreadPoolExecutor(max_workers=1)` as the queue, the funnel built by the
   first job, `modelSeconds` = generation only, `totalSeconds` = whole job incl. model loading on the first one,
   `PyGenerator`, sources = the 5 context chunks with `number`/`sourceId`/`title`/`preview` (first 100 chars)),
   `errors.RagJobNotFoundError` (404 `RAG_JOB_NOT_FOUND`, not in the catalog), `dependencies.ragService` (one instance
   for the app) + `getRagService`, router in `app.py`. User's choices: polling (not streaming), load on first question
   (not at startup), queue (not 409), both timings. Tests: `tests/rag/testRagRoutes.py` (4: 422s, 404) and
   `testRagService.py` (2: unknown job, `failed` path by replacing `answerQuestion` on a real instance) run in the normal
   suite: 192 pass + 10 deselected. `testRagRoutesWithModel.py` (rag marker, 2 questions through the queue, reuses the
   session `funnel`). **Verified 2026-11-09 with the real models (user approved): `pytest -m rag` 10 passed in 2 min
   27 s**; the route test took 73 s for 2 queued questions, the 2nd job was `loading` while the 1st ran, both ended
   `done`. pyright: 0 errors in the new files. **Checked and closed:** in that run the first `POST /rag/questions`
   took 12.3 s to return its 202. Not reproduced in 4 more tries (50 ms, 450 ms, 453 ms, 1 ms), including with qwen
   warm and ~11 GB swap in use. A heartbeat thread (wakes every 10 ms) never stalled while the funnel ran in the worker,
   so the job doesn't hold the GIL against requests. That run was slow overall (147 s vs 48–64 s for the same tests
   later), so it was a machine-wide memory stall, not the code. No code change. ~0.45 s on a fresh client's first
   request is normal.
2b. **OpenAI provider (2026-11-09, Claude on request, committed on `sprint-2`, not pushed, works against OpenAI).** Whole suite with `pytest -m "rag or not rag"`: 208 passed, 1 skipped (late interaction), 25 s. Verified with the
   user's key in `app/secrets/.env.dev`: `pytest -m rag` 11 passed + 1 skipped (late interaction, off for openai) in
   30 s (local run: 147 s); funnel 78 → 30 → 8 → 5; answers 0.8–6.7 s from the model; first run embedded the 78 chunks
   into `policies_py_openai`; the terminal showed queued → loading → crafting → done with the answer, matching
   correlation ids; `POST /rag/answers` returned the finished job (200) in 7.3 s. Why: the local stack (qwen 2.5 GB + nomic + 3 torch
   models) froze the 8 GB Mac. Selector: `PROVIDER = "openai"  # or "local"` near the top of `RAG/app_modular_rag.py`
   → `CONFIG = OPENAI_CONFIG | LOCAL_CONFIG`. OpenAI mode: `text-embedding-3-small` ($0.02/1M), `gpt-6-luna` with
   `reasoning_effort="none"` ($0.10/$0.50 per 1M, picked 2026-11-09 from developers.openai.com: gpt-5-nano is cheaper but
   shuts down 2026-12-11, gpt-4o-mini/gpt-4.1-mini shut down 2027-01-14, gpt-4.1-nano already gone), no temperature
   (reasoning models may refuse it), no late interaction (`use_late_interaction=False`), cross-encoder kept, own
   Chroma collections `policies_py_openai`/`policies_lc_openai` (1536-number vectors vs nomic's 768). nomic prefixes
   only for local (`document_prefix`/`query_prefix`). Both `Py*` and `LC*` classes switch (`ChatOpenAI`,
   `OpenAIEmbeddings`). Packages: openai 3.48.0, langchain-openai 1.7.4 (nothing existing moved).
   `app/secrets/.env.example` lists every variable name, no values. `.gitignore` ignores the folder's contents
   (`**/secrets/*`) with an exception (`!**/secrets/.env.example`); ignoring the folder itself (`secrets/`) would make
   the exception impossible. `.env.dev`/`.env.prod` stay ignored by their own lines too. The RAG module loads `secrets/.env.dev` itself for CLI runs.
   Service changes: RAG imported lazily (app import 0.6 s, no torch until the first question); terminal JSON lines per
   job: `RAG job queued` → `RAG job loading the pipeline (first question)` → `RAG job crafting the answer` →
   `RAG job done` with `answer`, `sources`, `model_seconds`, `total_seconds` (or `RAG job failed`, ERROR, `error_type`);
   same `correlation_id` as the request; the **question is never logged** (logging_requirements forbid complaint
   narrative). New `POST /rag/answers` waits (≤ 300 s) and returns the finished job in one response, for `/docs`
   (Swagger shows one response per call, so it can't show "loading" then the answer). Tests: 197 pass + 12 deselected,
   pyright 0 errors. The browser (`/docs`) was not checked: no browser tools in that session.
3. Later (user's plan): split the file into modules, rename to camelCase, add a `requirements.txt` for `app/`.
4. Push `sprint-2` and open a PR to `main` for the RAG work when the user asks (nothing pushed yet).

**Older items:**

0. 2.4.1: check the definitions in the summary against 2.2.2, then commit on a feature
   branch and open the PR "[Consultant name] Read and Analyze Complaint Data with Python (Week 2)".
1. Review `docs/` backlog + open assumptions CL-A01…A06 (clarification_log.md) with the coach.
   Plan already absorbs CL-003…CL-006.
2. Review the plan's stack choices (SQLite + FTS5, FastAPI, Typer, Claude `claude-opus-5-5`
   behind a fake-able `LlmClient`, fixed workflow — no agent). See `research.md`.
3. `/speckit-implement` starting with the MVP (Phases 1–3 = Sprint 1 DoD): implement (schema, seed data,
   query pack, setup utility, SQL/RAG decision matrix).
4. Later: specify feature 002 (customer-facing intake).

## 7. Traps

- **RAG: never run Ollama-backed code without asking.** The Mac has 8 GB; RAG-Test measured 18 s to 3 min per
  question with heavy swapping. The user works in parallel. `pytest -m rag`, `python -m RAG.app_modular_rag` and
  `build_funnel` all call Ollama.
- **RAG: run it as a module from `app/`** (`python -m RAG.app_modular_rag`), not `python RAG/app_modular_rag.py`:
  the file imports `database.chromaManager`, which only resolves with `app/` on the path.
- **RAG: `pytest.ini` has `-m "not rag"` in `addopts`.** `pytest tests/rag/testRagPipeline.py` alone deselects
  everything; pass `-m rag`. The 4 policy-reading tests import torch, which adds ~3 s to every normal run.
- **RAG: the chunk cache goes stale.** `app/RAG/chunks/chunks_docx.json` is not rebuilt when the policies, manifest
  or chunk settings change; delete it. Chroma keeps old chunk ids too, so a changed policy also needs its collection
  rebuilt.
- **RAG: `build_splitters` loads `all-mpnet-base-v2`.** Calling it per policy loaded the model 12 times (11 s); it is
  now built once in `PyDocxChunker.load` and passed to `_split`. Keep it out of loops.
- **RAG route: `RagService` is one shared instance** (`dependencies.ragService`), unlike the per-request services.
  Don't create it per request or the jobs and loaded models disappear. Jobs are in memory: lost on restart and never
  cleaned up. Tests swap it with `app.dependency_overrides[getRagService]` and must reset the overrides.
- **`fastapi dev` "not reachable" but port 8000 is open**: check `ps -o pid,state -p <pids>`. State `T` = suspended
  by Ctrl+Z (happened 2026-11-09). Fix: `fg` in that terminal, or `kill -CONT <reloader pid> <worker pid>`. Stop the
  server with Ctrl+C, never Ctrl+Z.
- **RAG route: stopping uvicorn while a job runs waits for that job** (the worker thread isn't a daemon).
- **RAG route: importing `app.py` now imports torch and the RAG libraries** (through `dependencies.py`), so every
  TestClient test and `uvicorn` start pays ~3 s, but no model is loaded until the first question.
- **pyright: `app.py` lines 27–31 have 5 errors** (`add_exception_handler` with handlers typed to one exception). They
  were there before the RAG work and don't affect running.
- **RAG: `bm25_k` (100) is bigger than the corpus (78 chunks)**, so BM25 currently keeps every chunk and only the
  later stages narrow anything. Not a bug, just a setting carried over from the 351-chunk PDF.
- **python-docx `Document` vs LangChain `Document`**: the RAG file uses `import docx` / `docx.Document(...)` because
  `from docx import Document` would shadow `langchain_core.documents.Document`.
- **pip: don't install the RAG packages with plain `pip install`.** Chromadb pulls an opentelemetry exporter that
  wants 1.45.2 while the app has 1.45.1; versions were pinned with a constraints file (app versions win) so nothing
  existing moved.
- **`.gitignore` had no final newline**; appending to it glued the new line onto `documentation/`. Check the end of
  the file after appending.

- The course "complaints.csv" was really an **Excel workbook** (`file` says "Microsoft Excel
  2007+"); the script stops with "is not a csv text file (is it an excel file?)". The original is
  kept as `deliverables/complaint_analysis/data/complaints.xlsx`; `complaints.csv` was converted
  once with openpyxl (installed in `.venv`, not a script dependency), dates as YYYY-MM-DD. Headers
  are `date_opened`/`date_closed` and statuses title case incl. `In Review` — handled by `RENAME`
  and `upper().replace(" ", "_")` in the script.
- `complaint_analysis_summary.md` is generated by the script (edit the script, not the file).
  `failure_test_results.md` is hand-written — re-run the 4 cases and update it if behaviour changes.
- Looping `for args in "a b" ...; python script.py $args` in zsh passes one argument (no word
  splitting) — run the cases one by one.
- In zsh, `echo ===TEXT` fails with "==TEXT not found" (`=` expansion). Use `echo '---'`.
- The exercise database is **not** the `data-model.md` schema: it uses `priority` (not `urgency`),
  has `complaint.date_closed`, and history uses `new_status`/`history_id`. Don't write exercise SQL
  from `data-model.md` columns (`urgency`, `channel`, `narrative`, `segment`) — `Unknown column` errors.
- **2026-11-02: every column in `app/models/models.py` now matches the real MySQL type, length and
  nullability** (checked by compiling each model column with the MySQL dialect against
  `inspect(engine).get_columns`: 0 mismatches). Enum columns use
  `SqlEnum(X, values_callable=getValues, native_enum=False, length=N)` because the DB stores plain VARCHARs.
  Columns the DB allows NULL are `Mapped[X | None]` (e.g. `customer.segment`/`email`, `complaint.priority`/
  `assigned_analyst_id`, `complaint_status_history.changed_by`); "required" rules live in schemas/services.
  The bad `Account.accountNumber` FK was removed by the user (now plain `"account_number"`). Not mapped yet:
  `account.current_balance`, `account.opened_date` (NOT NULL), `complaint.account_id`.
- `app/` models: the real MySQL tables (checked 2026-10-29 with `sqlalchemy.inspect`) use
  VARCHAR(50) ids, VARCHAR(100) names, and plain VARCHAR columns for enums (not MySQL ENUM). Stored
  enum text is the **value** (`Retail`, `Analyst`), so `values_callable=getValues` is needed. Pass
  the function `getValues`, not `getValues(SomeEnum)`, which is a list and fails at import. Use
  `mapped_column("snake_name", ...)` so camelCase attributes map to the snake_case columns.
- The real `complaint` table has NOT NULL `channel` (values `Phone`/`Email`/`Branch`/`Web`) and
  `complaint_text`, plus nullable `account_id`; the `Complaint` model has none of them, so inserting a
  complaint fails with `(1364, "Field 'channel' doesn't have a default value")`. Reading works. Real
  `customer` also has `phone_number` and `date_created` (nullable, not in the model).
- `ComplaintRepository.updateStatus` uses an ORM `update()`, which also changes the `complaint` object
  already loaded in the Session. Read `complaint.status` **before** calling it if you need the old value
  (done in `updateComplaintStatus`), or the history row gets old == new.
- To test code that calls `commit()` against the real DB without saving: open `conn = engine.connect()`,
  `outer = conn.begin()`, `Session(bind=conn, join_transaction_mode="create_savepoint")`, then
  `outer.rollback()` at the end.
- Inserts that are rolled back still use up MySQL AUTO_INCREMENT numbers, so after the rollback tests the
  next real `complaint_status_history.history_id` skips a few (it was 34 in a test while 30 rows exist).
  Harmless, but don't expect ids to be gapless.
- **3.3.2 errors**: `AppError` inherits from `ValueError`. A route that still has `except ValueError` catches it
  before the global handler and the catalog code is lost — don't add those back. A plain `ValueError` from a
  service (e.g. "Could not update ... email") is now a 500 `INTERNAL_ERROR` on purpose.
- An `add_exception_handler(Exception, ...)` handler runs outside the middleware (no log line, no header), which
  is why the catch-all 500 lives in `correlationMiddleware.py`. The handler → middleware hand-off of the error
  code goes through `request.state.errorCode`.
- Never log `str(e)` for DB errors: `IntegrityError` text contains the inserted values (complaint narrative).
- Tests that use `app.dependency_overrides` must reset it in `tearDown`, or the broken DB/service leaks into
  the next test.
- **pytest**: test files are camelCase, so `pytest.ini` sets `python_files = test*.py`; without it pytest finds
  nothing. Test files can't import from `conftest.py` under importlib mode — share values through fixtures.
- **Integration fixture**: the seed must be `session.commit()`ed (releases a savepoint only), or a test's
  `dbSession.rollback()` after an `IntegrityError` also wipes the seed.
- **Ids sort as text**: `"CMP999" > "CMP1000"` in MySQL (verified), so id generation repeats `CMP1000` after 999.
  MySQL lookups are case-insensitive (`cus001` finds `CUS001`, verified).
- **Test skips look green**: nearly all service tests skip when MySQL is unreachable, so check the skipped count.
- **Test transactions**: never open a separate `Session(engine)` to check a test's write; only the test's own session
  sees the uncommitted outer transaction. Fake ids must stay above the course ids because new ids follow the highest one.
- The two example complaint IDs in the requirements use different digit counts
  (`CMP-2026-0042` vs `CMP-2026-00481`); the constitution standardizes on 5 digits.
