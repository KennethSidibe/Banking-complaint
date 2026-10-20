# Handoff — Banking Complaint Investigation Assistant

_Last updated: 2026-10-20_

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
- **Not started**: any code, SQL schema, seed data, query pack, Python setup
  utility, SQL/RAG decision matrix, evaluation set. Nothing has been run or tested.
- Constitution + spec committed in `9274eea` on branch `user-stories-backlog`; plan artifacts
  are not yet committed.

## 3. How to run it

There is nothing runnable yet. Spec Kit workflow commands (Claude Code slash commands):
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

## 6. Next steps

1. Review `docs/` backlog + open assumptions CL-A01…A06 (clarification_log.md) with the coach.
   Plan already absorbs CL-003…CL-006.
2. Review the plan's stack choices (SQLite + FTS5, FastAPI, Typer, Claude `claude-opus-5-5`
   behind a fake-able `LlmClient`, fixed workflow — no agent). See `research.md`.
3. `/speckit-implement` starting with the MVP (Phases 1–3 = Sprint 1 DoD): implement (schema, seed data,
   query pack, setup utility, SQL/RAG decision matrix).
4. Later: specify feature 002 (customer-facing intake).

## 7. Traps

- In zsh, `echo ===TEXT` fails with "==TEXT not found" (`=` expansion). Use `echo '---'`.
- The two example complaint IDs in the requirements use different digit counts
  (`CMP-2026-0042` vs `CMP-2026-00481`); the constitution standardizes on 5 digits.
