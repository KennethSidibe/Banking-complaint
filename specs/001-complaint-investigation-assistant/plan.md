# Implementation Plan: Complaint Investigation Assistant

**Branch**: `user-stories-backlog` (feature dir `001-complaint-investigation-assistant`) | **Date**: 2026-10-19 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-complaint-investigation-assistant/spec.md`

## Summary

Build a Python service that lets a Complaint Analyst open a captured complaint and receive an
evidence-separated case summary, deterministic category/urgency triage, an advisory
recommendation with a confidence statement, a mandatory Supervisor review gate for sensitive
outcomes, and an append-only audit history.

Technical approach (see [research.md](research.md)):

- **Exact facts** come from a SQLite database through repository functions using parameterized
  SQL only.
- **Policy evidence** comes from SQLite FTS5 (BM25) search over chunked synthetic policy
  documents. Every chunk carries its citation metadata and an access label.
- **Generated text** (summary wording, recommendation, confidence statement, draft replies) comes
  from Claude (`claude-opus-5-5`) via structured outputs. It sits behind an `LlmClient` interface
  with a deterministic fake for tests and offline runs.
- **Orchestration** is a fixed, code-controlled workflow (state machine), not an autonomous
  agent. The step order is fully specified, so model-driven tool selection adds risk without
  value (Constitution V).
- **Intake extraction** (CL-003) runs at capture as `SYSTEM`: rules first, then the LLM, with
  every value verified in code against a quoted narrative span. Missing fields feed triage.
  This is the Sprint 1 prompt-based intake prototype, with its own versioned eval suite.
- **Work assignment** (CL-004): an urgency-sorted unassigned queue with no narrative or personal
  data, an atomic claim, and Supervisor reassignment.
- **Privacy** (CL-005): masked by default. The assigned analyst can reveal one field at a time,
  with a reason, and each reveal is audited. Masked-only types feed the LLM and drafts.
- **Review due times** (CL-006): a business-hour clock (Monday–Friday 09:00–17:00 ET). Critical
  reviews are due in 1 business hour and High reviews in 1 business day. Overdue status is
  derived when read and shown first. Nothing escalates automatically.
- **Interfaces**: a FastAPI JSON API with role checks, minimal server-rendered pages for the
  analyst and supervisor, and a Typer CLI as the Sprint 1 setup utility.

## Technical Context

**Language/Version**: Python 3.12+ (developed on 3.14), managed with `uv`

**Primary Dependencies**: FastAPI, Pydantic v2, Jinja2, Typer, `anthropic` (official SDK),
stdlib `sqlite3` and `logging`

**Storage**: SQLite 3 file database (`var/complaints.db`), FTS5 virtual table for policy chunks;
schema in `src/complaint_assistant/db/schema.sql`

**Testing**: pytest, FastAPI `TestClient`, fake LLM for deterministic tests; separate eval
runner over a versioned 100-case synthetic set

**Target Platform**: Local developer machine (macOS/Linux); single process

**Project Type**: Web service with CLI utility (single Python project)

**Performance Goals**: Workflow from opening a complaint to summary plus next action takes under
2 min for at least 95% of evaluation cases (SC-008). Deterministic steps take under 1 s; the
remaining time goes to the LLM calls.

**Constraints**: Synthetic data only. No secrets in the repo (`ANTHROPIC_API_KEY` via env).
Parameterized SQL only. Audit table is append-only. Personal data is masked before display and
before any LLM call. The system must run fully offline with `LLM_PROVIDER=fake`.

**Scale/Scope**: Training scale. About 50 customers, 80 accounts, 300 transactions, 120
complaints, 6 to 10 policy documents, 100-case eval set, and a handful of concurrent users.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | How the plan complies | Status |
|---|---|---|
| I. Synthetic data & secret hygiene | Seed data generated from fictional fixtures. `.env.example` lists `ANTHROPIC_API_KEY`, `LLM_PROVIDER`, `DATABASE_PATH`, `LOG_LEVEL`. `.env` is git-ignored. | PASS |
| II. Human authority | Review gate implemented as workflow state `AWAITING_REVIEW`. The finalize step checks for a recorded Supervisor decision. Self-approval is rejected in the service layer and audited. No customer send path exists. Overdue reviews are only flagged, never decided or escalated automatically (R14). | PASS |
| III. Evidence provenance | `CaseSummary` has four typed sections. Every `VerifiedFact` carries `source_table` and `source_id`. Every `PolicyEvidence` carries `doc_id`, `title`, `version`, `effective_date` and `section`. LLM output can only fill `GeneratedAnalysis`, and its cited IDs are validated against retrieved evidence. | PASS |
| IV. No invention | Narrative stored in an immutable column. Extraction returns `None` and records it in `missing[]`. Urgency returns `NEEDS_INFORMATION`. Ambiguous classification returns several candidates and sets `needs_human_confirmation`. Intake values without a verified narrative span are dropped as `INVENTED_VALUE` (R13). | PASS |
| V. Right technique | SQL for facts, FTS5 retrieval for policy, typed service functions for actions, and deterministic rules for urgency and keyword classification. The LLM is used only for wording and for classification fallback. The agent is rejected (see research R6). | PASS |
| VI. Auditability | `complaint_status_history` and `audit_event` tables. Every service call writes an audit row in the same transaction. `CMP-YYYY-NNNNN` IDs are enforced by a CHECK constraint. | PASS |
| VII. Least privilege | Role checks per endpoint. Repositories are scoped by `complaint_id → customer_id`. Retrieval filters by access label. The LLM receives no DB or tool access, only a masked evidence bundle (enforced by `Masked*` types). The queue hides narratives until a complaint is claimed. Field reveals are limited to the assigned analyst and audited (R15, R16). | PASS |
| VIII. Tested & reproducible | `complaints db reset` rebuilds the schema and seed data. Urgency boundary tests use parametrized cases. Eval set versioned in `eval/datasets/v1/`. Structured JSON logging. | PASS |

No violations. Complexity Tracking is empty.

**Post-design re-check (after Phase 1, re-run 2026-10-19 after clarifications CL-003 to
CL-006)**: PASS. The intake extraction table, claim and reassign endpoints, reveal endpoint and
review due times introduce no new projects, no agent loop, no direct LLM-to-DB path, and no
automatic decisions.

## Project Structure

### Documentation (this feature)

```text
specs/001-complaint-investigation-assistant/
├── plan.md              # This file
├── research.md          # Phase 0 decisions
├── data-model.md        # Phase 1 entities, constraints, state machine
├── quickstart.md        # Phase 1 validation guide
├── personas.md, current_state_journey.md, assisted_journey.md
├── clarification_log.md, alignment_notes.md
├── contracts/
│   ├── http-api.md      # REST endpoints, roles, request/response shapes
│   ├── cli.md           # Setup utility commands
│   └── llm-outputs.md   # Structured-output schemas the LLM must return
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
pyproject.toml
.env.example
src/complaint_assistant/
├── config.py                 # Settings from env vars
├── logging_setup.py          # JSON structured logging
├── cli.py                    # Typer app: db init/seed/reset/validate/summary, policies index, eval run
├── db/
│   ├── schema.sql            # Tables, CHECKs, append-only triggers, FTS5
│   ├── connection.py
│   └── repositories/         # customers, accounts, transactions, complaints, service_requests,
│                             # policies, recommendations, reviews, audit (parameterized SQL only)
├── domain/
│   ├── models.py             # Pydantic models (CaseSummary, VerifiedFact, PolicyEvidence, ...)
│   ├── taxonomy.py           # Category enum + keyword rules
│   ├── urgency.py            # Pure urgency rules (most → least severe)
│   ├── classification.py     # Rules first, LLM fallback with candidates/uncertainty
│   ├── evidence.py           # Required-evidence map per category; missing/contradiction checks
│   ├── extraction.py         # Intake extraction: rules + LLM, span verification (R13)
│   ├── business_time.py      # Business-hour clock, injectable Clock (R14)
│   └── masking.py            # PII masking + Masked* types (R16)
├── retrieval/
│   ├── chunker.py            # Markdown policy docs → section chunks + metadata
│   └── policy_search.py      # FTS5 BM25 search with access-label filter
├── llm/
│   ├── client.py             # LlmClient protocol
│   ├── anthropic_client.py   # claude-opus-5-5, structured outputs, refusal handling
│   ├── fake_client.py        # Deterministic outputs for tests/offline
│   └── prompts/              # Versioned prompt templates
├── workflow/
│   ├── investigation.py      # State machine: intake→triage→investigation→recommendation→approval→response
│   ├── review.py             # Review requests, decisions, self-approval guard
│   └── audit.py              # Audit writer (same transaction as action)
└── api/
    ├── app.py
    ├── auth.py               # Stand-in identity: X-User-Id → users table → role
    ├── routes/               # queue, claim/reassign, complaints, intake, reveal, summary,
    │                         # recommendations, reviews, audit, drafts
    └── templates/            # Analyst case view, supervisor review view

data/
├── policies/                 # Synthetic policy/procedure markdown with front-matter metadata
└── seed/                     # Synthetic JSON fixtures (customers, accounts, transactions, complaints, users)

sql/queries/                  # Sprint 1 validated query pack (*.sql + expected results)
eval/
├── datasets/v1/cases.jsonl   # 100 synthetic cases with expected category/urgency/facts
├── datasets/intake_v1/cases.jsonl  # ≥ 40 narratives with expected fields + spans (SC-011)
├── run_eval.py
└── results/                  # Per-run, per-case outputs (git-tracked summaries)

docs/
├── business-problem-summary.md   # US-001 deliverable (personas live in specs/001-…/personas.md)
├── sprint-1-backlog.md           # US-001 + US-002 backlog
└── sql-rag-decision-matrix.md

tests/
├── unit/                     # urgency, classification, masking, evidence, chunker
├── integration/              # repositories on a temp DB, workflow end-to-end with fake LLM
└── contract/                 # HTTP API shapes and role/denial behavior
```

**Structure Decision**: A single Python package under `src/complaint_assistant/` with layered
modules. The `db`, `retrieval` and `llm` modules are adapters. `domain` is pure logic, `workflow`
orchestrates, and `api` and `cli` are the entry points. No separate frontend project:
server-rendered templates are enough for analyst and supervisor views at training scale.

## Delivery Phasing (input to /speckit-tasks)

1. **Sprint 1 Definition of Done**: docs (problem statement, personas, backlog, acceptance
   criteria), schema plus seed data, `complaints db reset`, validated query pack, SQL/RAG decision
   matrix, and the prompt-based **intake extraction prototype** evaluated on `intake_v1`
   (US-002.2, US-002.3, US-002.8).
2. **P2 first, as the intake foundation**: classification and urgency triage at capture, plus
   the unassigned queue, claim and reassign (US-002.4 to US-002.6, US-002.10).
3. **P1**: evidence-separated case summary (repositories, retrieval, evidence checks, masking
   and field reveal).
4. **P3**: recommendation with confidence statement and versioning.
5. **P4**: supervisor review gate, including due times and the overdue-first queue.
6. **P5**: status and audit history view.
7. **P6**: draft customer response.

## Complexity Tracking

No constitution violations to justify.
