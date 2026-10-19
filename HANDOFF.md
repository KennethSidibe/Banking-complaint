# Handoff — Banking Complaint Investigation Assistant

_Last updated: 2026-10-19_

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
- **Not started**: plan, tasks, any code, SQL schema, seed data, query pack, Python setup
  utility, SQL/RAG decision matrix, evaluation set. Nothing has been run or tested.
- The Sync Impact Report HTML comment at the top of the constitution should be removed before
  committing.
- `.claude/`, `.specify/`, `specs/` and this file are uncommitted on branch `user-stories-backlog`.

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
- **Old tasks.md discarded** — it will be regenerated from the new spec.
- Urgency thresholds are project rules from the domain guide, not real bank policy.

## 6. Next steps

1. Review the spec with the team/coach; optionally run `/speckit-clarify`.
2. `/speckit-plan` — pick database engine and Python libraries; include the constitution check.
3. `/speckit-tasks`, then implement Sprint 1 Definition-of-Done items first (schema, seed data,
   query pack, setup utility, SQL/RAG decision matrix).
4. Later: specify feature 002 (customer-facing intake).

## 7. Traps

- In zsh, `echo ===TEXT` fails with "==TEXT not found" (`=` expansion). Use `echo '---'`.
- The two example complaint IDs in the requirements use different digit counts
  (`CMP-2026-0042` vs `CMP-2026-00481`); the constitution standardizes on 5 digits.
