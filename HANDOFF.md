# Handoff — Banking Complaint Investigation Assistant

_Last updated: 2026-12-09 (API-only switch for EC2 committed and pushed to `sprint-2`, in PR #5). Trimmed 2026-11-17 Trimmed that day to current state only; the detailed history is in git
(`git log -p HANDOFF.md`, last long version is commit `1adf7db` plus that day's working copy)._

## 1. What this project is

An FDM training project (AI Forward Deployed Engineer course), built week by week from the exercise
briefs in `exercices/`. The product is an assistant for a fictional bank's complaint analysts: today
they check records and policy documents by hand, which is slow, inconsistent and hard to audit. The
assistant gathers exact facts from the database (SQL), finds cited policy passages (RAG), and drafts
a recommendation, while every sensitive decision stays with a human Supervisor. It never decides a
high-risk outcome or contacts customers. All data is synthetic. Week 5 (now) adds a controlled agent.

## 2. Current state

**Git**: branch `sprint-2`. On 2026-11-24 everything (RAG split, CI, Week 5 tools, agent, agent tests,
`.vscode/settings.json`) was committed in 12 small commits up to `93a904d` and pushed; PR #4 (`sprint-2` → `main`)
was merged the same day. `origin` now points at `https://github.com/KennethSidibe/Banking-complaint.git`.
PR #1 (Week 1 spec, `exercise_1.3.1-deliverables`) is still open.
**Pushed 2026-12-09 as PR #5** (`sprint-2` → `main`, open, not merged): `7749748` human approval loop, `5fc2ba9`
its tests, `639c070` MCP server, `13f290d` its tests, two handoff commits. CI's first real run was in progress.
The API-only switch (below) was committed and pushed to `sprint-2` the same day, so it is in PR #5 too.
**Uncommitted**: `Dockerfile` + `.dockerignore` at the repo root (never built: Docker Desktop wasn't running).

**API-only switch (2026-12-09, for the EC2 t3.micro, 1 GB RAM)**: `USE_LOCAL_MODELS=false` in `.env.dev`
(read in `RAG/config.py`, default on). Off = no cross-encoder or late interaction (imported only inside
`build_funnel` now, so torch is never imported), policies split with tiktoken `cl100k_base` instead of
all-mpnet-base-v2 (own cache `RAG/chunks/chunks_docx_tiktoken.json`, so chunk ids differ from the Mac's),
`CONFIG` forced to openai, `AgentService.createJob` refuses `provider: "local"` (422). Install
`app/requirementsAws.txt` there (no torch/transformers/sentence-transformers; 438 MB venv vs several GB).
Verified: `pytest` 366 passed (5 new in `tests/testApiOnlySwitch.py`); a scratch py3.13 venv from
`requirementsAws.txt` started the app with the switch off: no torch in `sys.modules`, 78 tiktoken chunks,
`/health/ready`, `/mcp` getComplaint, local provider → 422. **Not run: the API-only funnel itself** (embeds the
tiktoken chunks with OpenAI; happens on the first RAG question on EC2). Ranking without the cross-encoder was never
evaluated (`testRetrieval.py` / agent eval cases were measured with it).

**EC2 (user's, 2026-12-09)**: t3.micro, Amazon Linux 2023 (system python3 is 3.9: never replace it), repo cloned at
`/home/ec2-user/Banking-complaint`, venv at `app/.venv` on Python 3.13 from `uv` (`~/.local/bin/python3.13`).
Secrets: the user chose a plain `app/secrets/.env.dev` on the instance (SSM was discussed, not used). MySQL on the
instance, seeded with `CI=true python -m tests.seedCiDatabase`. Installing full `requirements.txt` froze the
micro (out of memory); that's why the switch exists.

**FastAPI app (`app/`) — works.** Course MySQL DB. Layers: routes → services → repositories → SQLAlchemy 2.0
models. Mapped tables: `customer`, `account`, `complaint`, `complaint_status_history`, `employee`.
Routes: customers (GET, POST, PATCH email), employees (GET list, POST, PATCH email), complaints (GET list, POST),
`POST /complaintStatusHistory/` (status change + history row), health, RAG (below). Error catalog
(`errors.py`, `errorHandlers.py`), JSON logs with correlation ids (`correlationMiddleware.py`, `loggingConfig.py`).
**Tests: `pytest` → 366 passed, 0 skipped, 41 deselected (32 `rag` + 9 `agent`)**, last run 2026-12-09.

**Human approval loop (2026-11-27, for the demo) — built, not tried with a model.** Body flag
`requireApproval: true` on `POST /agent/investigations` and `/agent/recommendations`: after `submitRecommendation`
the job stops at `awaitingApproval` with the draft in `run.draft`, nothing saved. `POST
/agent/investigations/{jobId}/review` `{approved, feedback}`: approve → `saveResult`, `done`; reject → back in the
queue, `InvestigationAgent.revise` adds the feedback to the same conversation (`AgentRun.messages`) and the loop
runs again → `awaitingApproval`; after `MAX_REVIEW_ROUNDS` (3, `agentConfig.py`) rejections → `rejected`, trace
in `audit_log` with status `rejected` (actionType still `AGENT_RUN_FAILED`). Decisions in `AgentRun.reviews` and
`runDetails["reviews"]`. Without the flag nothing changed. Tests: `tests/agent/testHumanApproval.py` (9, no model);
real loop `testRejectedDraftIsFixedThenApproved` in `testAgentWithModel.py` (marker `agent`, **never run**, ask first).
Demo commands: `documentation/CHEATSHEET.md` section 4.

**MCP server (2026-11-27) — works.** `POST /mcp` speaks MCP (JSON-RPC, Streamable HTTP, JSON answers only, no
SSE; `GET /mcp` is 405 on purpose) and exposes the agent's 10 lookup tools from `TOOL_REGISTRY` through
`LookupTools.callTool`, on the agent's read-only MySQL account. Methods: `initialize`, `ping`, `tools/list`,
`tools/call`; notifications get 202. Shortcuts for `/docs`: `GET /mcp/tools`, `POST /mcp/tools/{toolName}`.
Written by hand, no `mcp` package. Verified: 17 tests in `tests/mcp/testMcpRoutes.py`, plus a live curl against
uvicorn (initialize, notification 202, `getComplaint` CMP001 on the course data, GET 405). **Not tried yet: a real
MCP client** (`claude mcp add`, MCP Inspector) and `searchPolicies` through MCP (OpenAI). Usage:
`documentation/MCP_CHEATSHEET.md` (gitignored folder, like `CHEATSHEET.md`).
Not done: Exercise 3.3.1 transactions (`ComplaintStatusHistoryService` still commits by itself), GET one complaint,
customer complaint history, PATCH status route, "analyst must have the Analyst role" (`EmployeeService.isAnalyst`
exists, unused), escalation indicators.

**Course DB has 16 tables, the app maps 13** (2026-11-17 added `service_request`, `transactions`, `fee`,
`policy_document`, `policy_section`, plus `complaint.account_id`, `account.current_balance`/`opened_date`; checked
against MySQL: every column mapped, types match). 2026-11-19 added `investigation`, `recommendation`, `audit_log`. Not mapped yet:
`review_request`, `review_decision`, `customer_response`.

**RAG (`app/RAG/`) — works, provider OpenAI.** Policies: the `.docx` files in `policies/` (approved rows of
`knowledge_base_manifest.csv`, 78 chunks). Funnel BM25 → bi-encoder (Chroma) → cross-encoder → 5 context chunks →
LLM (late interaction is off for OpenAI). HTTP: `POST /rag/questions` (202 + `jobId`), `GET /rag/questions/{jobId}`,
`POST /rag/answers` (waits). Jobs live in memory in the shared `RagService`, not in the DB.
**Split into 13 modules on 2026-11-16, reviewed by the user and committed 2026-11-17.** After the split, verified:
every module imports alone, the normal suite (202 passed, same as before), the new Chroma helpers on a throwaway
store. **Not verified after the split: `pytest -m rag` and `python -m RAG.pipeline`** (they call OpenAI, need the
user's OK). Last real run with models was 2026-11-09 (all passed). `testRetrieval.py` (19 cases from `test_case.md`,
writes a report to `tests/rag/results/`) has never run against OpenAI.

**CI — written, never run on GitHub.** `tests.yml` (MySQL 9.6 service, Python 3.13, CPU torch, seed script,
`pytest -rs`), `pullRequestChecks.yml` (calls it on PRs to `main`), `ciFailureIssue.yml` (opens an issue on
failure, only works once on `main`). Verified locally 2026-11-15 on py3.13 + a throwaway MySQL: 202 passed, 0 skipped.

**Week 5 agent — started.**
- `exercices/5_/week5Guide.md`: plain-words guide to the 10 briefs (the briefs share one template).
- `specs/agent/agent_spec.md` (5.1.1, user's first draft) and `specs/agent/tool_catalogue.md` (5.1.2, user's).
  Feedback given on the spec: "Produces: investigation" contradicts "Never creates investigation"; recommendation
  needs detail (draft, labelled, facts/policy/generated kept apart); missing reads (customer/account masked,
  transactions); missing "never" rules (unmasked data, status changes, other complaints, inventing facts);
  missing input, failure behaviour and open questions sections. `plan.md` and `tasks.md` (also 5.1.1) not written.
- **Tool schemas (5.1.2)**: models in `app/schemas/toolSchemas.py`, the tool list in `app/agent/toolRegistry.py`
  (`ToolDefinition` + `ToolRegistry`: get/has/names/all/readOnlyTools/toJson/writeJson; duplicate names refused), which generates
  `specs/agent/tool_schemas.json` (`python -m agent.toolRegistry` from `app/`). 10 read-only tools, `ToolError`,
  and `RecommendationDraft` (the agent's output, not a tool). `tool_error_matrix.csv` not written yet.
- **Lookup tools (5.2.1), built 2026-11-17, layered 2026-11-18**: `app/agent/tools.py`, class
  `LookupTools(toolService)`, one method per tool + `callTool(name, arguments)` (validates arguments, runs the tool,
  turns every failure into a `ToolError` with a next step from `NEXT_STEPS`). Layers: `tools.py` → `ToolService`
  (`services/toolService.py`, the allow-list, finds everything through the complaint id) → entity services
  (`accountService`, `serviceRequestService`, `transactionService`, `feeService`, `policyService`, plus the existing
  ones; `ComplaintService.getLinkedAccountId`, `CustomerService.getCustomerWithoutContactDetails`) → read-only
  repositories. Built in one place: `dependencies.buildLookupTools(session, policyFunnel=None)`; the agent's session
  is `dependencies.getToolSession()` on `databaseManager.agentEngine` (`AGENT_DB_USER`/`AGENT_DB_PWD`).
  Tests: `tests/agent/testTools.py` (32, normal run; searchPolicies there uses the real BM25 + cross-encoder),
  `tests/agent/testToolBoundaries.py` (fails if `tools.py` imports repositories/database/models or a service other
  than ToolService), `tests/agent/testAgentDatabaseAccess.py` (30, what MySQL allows the agent account; skipped
  without `AGENT_DB_USER`), `tests/rag/testSearchPoliciesTool.py` (rag marker, **never run yet**).
  An earlier LangGraph-style graph draft was deleted on 2026-11-17.
- **Investigation agent (5.2.2), built 2026-11-19. Local run on CMP001 works end to end
  (2026-11-19 13:07, ~65 s, 6 model calls, 11.8k tokens, saved and rolled back). ** Seen in the draft: skipped `getTransactions` on a fee dispute, names the customer in
  the text (allowed, not contact details), confidence 80 for a fairly vague draft.
  CMP031 (no account) local run 2026-11-19 19:21: done, handled NO_ACCOUNT_LINKED and continued. Problems in the
  draft: "manual identity resolution next action" is NOT in the cited chunk or the complaint (close to KB-001 chunk
  `6036cb790237`, which may or may not have been returned: the trace keeps only 200 chars of output, so the
  returned chunkIds can't be checked); "no account linked" missing from factsUsed; factsUsed lists a policy (KB-003)
  as a fact; confidence 70. Fixed 2026-11-19: `TraceStep.chunkIds` (chunks each search returned) + prompt rules
  (tool errors are facts, no policy in factsUsed, every sentence needs a fact or citation, confidence < 50 when a
  key fact is missing). Rerun 19:58 (qwen3 4B): fixed = "no account" in text and factsUsed, no policy in factsUsed;
  the trace shows `6036cb790237` (KB-001) WAS returned, so "identity information" came from it, not invented.
  Still wrong: cites `ea777550bd60` for that KB-001 claim (wrong chunk), and KB-001 is about a customer with no id
  while CUS011 is known; confidence still 70; customer/complaint facts used but not in factsUsed; the search
  question is the prompt's example word for word ("overdraft fee reversal rules") in every run, even for a plane
  ticket. Example question removed from the prompt 2026-11-19 (step 3 now says: write it from THIS complaint).
  Rerun 20:09: question "How to resolve overcharged fees for plane tickets", top chunk `de93e3adde38` (KB-003,
  includes the FEE-02 "missing amount" case, a good match). Every claim checked against the DB and the chunk: all
  supported, citation correct, priority/status right, 5 model calls (skipped getFees after NO_ACCOUNT_LINKED).
  Still off: confidence 60 (prompt says < 50 with a key fact missing); suggests "retrieve fee records" without
  saying the account must be linked first. Confidence cap added 2026-11-19: `InvestigationAgent.capConfidence`,
  settings `MISSING_FACT_ERRORS` / `MISSING_FACT_CONFIDENCE_CAP` (49) in `agentConfig.py`; the trace's submit step
  says "Confidence capped from X to 49 (NO_ACCOUNT_LINKED)". Rerun 20:15: same draft (temperature 0), 60 → 49.
  **First OpenAI run, CMP031, 2026-11-19 20:18**: done in 22 s, 4 model calls (asked several tools at once),
  7.9k in / 371 out tokens, **$0.00098** counted. Clearly better than qwen3: specific search question (maxResults 5),
  every sentence attributed, all claims checked against the complaint and `de93e3adde38`, no customer name,
  confidence 38 on its own (cap not needed), needsHumanApproval false (defensible: no money action).
  Quirk: cites facts as `[CMP031]` in the text, the same brackets as chunk citations; decide whether to forbid it.
  `POST /agent/investigations` `{complaintId, analystId, provider: "openai"|"local"}` → 202 + `jobId` (checks the
  complaint exists and the employee is an Analyst first: 404 / 422 `NOT_AN_ANALYST`, 429 `AGENT_BUDGET_EXCEEDED`);
  `GET /agent/investigations/{jobId}` → status queued/running/done/failed, `run` (trace, model calls, tokens),
  `result` (recommendationId, investigationId, draft, recommendationText = the saved text).
  **`POST /agent/recommendations`** (added 2026-11-19 on the user's request, like `/rag/answers`): same body, waits
  up to `WAIT_SECONDS` (300) and answers 200 with the finished job (done: draft + saved text; failed: error);
  still queued/running after that → same job, keep polling with GET. Same queue as the 202 route. Files: `agent/agentConfig.py` (models + cost limits),
  `agent/investigationAgent.py` (system prompt, loop, guardrails, trace), `agent/usageBudget.py` (daily OpenAI
  tokens in gitignored `agent/openaiUsage.json`), `services/agentService.py` (jobs, one worker thread, like
  RagService), `services/recommendationService.py` (saves the draft), `repositories/investigationRepository.py`,
  `repositories/recommendationRepository.py`, `schemas/agentSchemas.py`, `api/agentRoutes.py`.
  Loop: LangChain `ChatOpenAI` (gpt-6-luna) / `ChatOllama` (qwen3-nothink) + `bind_tools`, our own while-loop
  (no langgraph). The model ends with a pseudo-tool `submitRecommendation` (`AgentAnswer` schema); the code adds
  complaintId + label to make the `RecommendationDraft`. Checked in code, not only in the prompt: other complaint
  ids → `NOT_ALLOWED`; cited chunkIds must come from this run's `searchPolicies` (`UNKNOWN_CITATION`); a ToolError
  whose `nextStep` starts with "Stop" ends the run (job failed, nothing saved).
  Saving: reuses the analyst's open investigation (`completed_at` NULL) on the complaint or opens `INVnnn`, adds
  `RECnnn`, one commit. `recommendation_text` = labelled sections (draft label, recommendation, facts used, policy
  cited, needs approval); `confidence_score` = the model's 0–100 estimate.
  **Trace in the DB (user's choice 2026-11-19: audit_log, failed runs too)**: success → one `audit_log` row
  (`RECOMMENDATION`/RECnnn, `AGENT_RUN`, performed_by = launching analyst, details = run JSON with the trace) in the
  SAME commit as the investigation + recommendation; failure → `COMPLAINT`/CMPnnn, `AGENT_RUN_FAILED`, own commit,
  a failure to save it is only logged. `job.auditId` / response `auditId` point to the row. Details over 60,000
  chars lose their last trace steps (`traceCut: true`). Rejected: a new `agent_run` table (schema change).
  **Real data written 2026-11-19**: my API run INV011/REC011/audit 41 (CMP031); the user's own runs
  REC012/REC013 (CMP029, EMP007, OpenAI, both under INV012: the open investigation was reused), audit 45/46.
  Tests (no model): `testRecommendationService.py`, `testInvestigationAgent.py`, `testAgentRoutes.py`.
  Evaluation (marker `agent`): cases in `tests/agent/agent_recommendation_test_case.md` (AGT-01 CMP001 → KB-003,
  AGT-02 CMP014 → KB-004, AGT-03 CMP009 fraud → KB-002), run by `testAgentRecommendations.py`
  (`AGENT_TEST_PROVIDER=local|openai`), report in `tests/agent/results/<dd_mm_yy>/`. Local 2026-11-19: 2/3; AGT-03
  failed (KB-002 returned at rank 3 but cited a KB-010 casebook chunk about a duplicate charge; CMP009 not in
  factsUsed; treated the unrelated FEE009 as relevant; confidence 75). **OpenAI 2026-11-19 21:16: 3/3**, 45 s,
  $0.0035 for the 3; expected doc at rank 1/1/2, all cited; every quoted fact checked against the DB (TXN001,
  TXN009, SR002, SR009, channels): correct. AGT-03 cited KB-002 `bc61f7cad85e`, said "refer to fraud specialist,
  do not promise reimbursement", did 2 searches. Conclusion so far: gpt-6-luna is the provider to use; qwen3 4B is
  a free fallback that needs the code checks and still misses.
  With the model (marker `agent`, ask first): `testAgentWithModel.py`, writes `tests/agent/results/agent_traces.json`.
- **Agent MySQL account**: created by the user 2026-11-18. Grants are in `app/database/agentAccess.sql`
  (placeholders `{agentUser}`/`{agentHost}`/`{database}`, **the user runs it themselves** as admin; don't commit it
  filled in). SELECT on 8 tables + `customer` without `email`/`phone_number`; nothing else. Grants applied by 2026-11-19
  (`testAgentDatabaseAccess.py` passes). The file is `app/database/queries/agentAccess.sql`.
- Missing inputs (ask the coach): mock system contract template, mock systems, role policy matrix, agent evaluation
  set, the "tagged Week 4 release" (no git tags exist), and whether the briefs' `src/…`/`test_*.py` paths apply.

**Other work in the repo**
- `specs/001-complaint-investigation-assistant/` + `.specify/memory/constitution.md`: the Week 1 paper design
  (spec, plan, data model, tasks T001–T100). Use it for **rules** (roles, masking, audit, approvals). Its stack
  (SQLite, FTS5, no embeddings) and tasks were never built; the real app follows the weekly briefs instead.
- `evidence/`: 3.3.2 and 3.4.x evidence. `unit_test_plan.md` and `unit_test_report.txt` are **stale** (they describe
  the old fake repositories) and must be regenerated before resubmitting.
- `deliverables/complaint_analysis/`: Exercise 2.4.1, done but not committed; the user is redoing it themselves in
  `complaint_analysis_2.py`. Explained in `docs/exercise-2-4-1-explained.md`.
- `docs/sql-study-guide.md`: study notes, queries never run against a DB.
- `layered-architecture-demo/`: a teaching app, not a deliverable (stdlib only, `python3 main.py web`).

## 3. How to run it

`documentation/CHEATSHEET.md` (moved there by the user; `documentation/` is gitignored) is the user's presentation
cheatsheet: commands, demo inputs, settings, and how to run the agent locally from the terminal (section 5).
Keep it in sync when routes, settings or test counts change.

Needs `app/secrets/.env.dev` (variable names in `app/secrets/.env.example`: `DB_*`, `OPENAI_API_KEY`). Never read it.

```bash
cd app
../.venv/bin/uvicorn app:app --reload               # add --no-access-log to keep only the JSON log lines
../.venv/bin/python -m pytest                       # normal suite (366), no models; DB tests SKIP if MySQL is down
../.venv/bin/python -m pytest tests/mcp             # MCP server only (17)
claude mcp add --transport http banking-complaints http://localhost:8000/mcp   # connect Claude Code to the running app
../.venv/bin/python -m pytest -m rag                # RAG with real models + OpenAI: ASK the user first
../.venv/bin/python -m pytest -m rag tests/rag/testRetrieval.py -s   # retrieval report (OpenAI, ask first)
../.venv/bin/python -m pytest -m agent tests/agent/testAgentWithModel.py -k "local and CMP001"   # real agent run: ASK first
../.venv/bin/python -m RAG.pipeline "question"      # one question (no question = check_generate, 6 LLM calls)
../.venv/bin/python -m RAG.checks                   # manual stage checks (pick one at the bottom of checks.py)
curl -s -X POST localhost:8000/rag/questions -H 'Content-Type: application/json' -d '{"question": "Who must approve CAD 1,000.01?"}'
curl -s localhost:8000/rag/questions/<jobId>
curl -s -X POST localhost:8000/agent/investigations -H 'Content-Type: application/json' -d '{"complaintId": "CMP001", "analystId": "EMP001", "provider": "local"}'
curl -s localhost:8000/agent/investigations/<jobId>
```

Exercise 2.4.1: `cd deliverables/complaint_analysis && ../../.venv/bin/python complaint_analysis.py [CSV] [OUT_DIR]`.

## 4. Architecture and conventions

- **Working with this user**: they write most code themselves. Explain and guide; write code or install packages
  only when asked. Course code should look like a plain first draft. Explain simply (problem first, example).
- **Naming**: camelCase for files, variables and functions (test files `testX.py`). Exception: `app/RAG/` is still
  snake_case inside the files until its rename step.
- **App layers**: `api/*Routes.py` → `services/*Service.py` → `repositories/*Repository.py` → `models/models.py`.
  Repositories take a `Session` in `__init__`, services take repositories (dependency injection, wired in
  `dependencies.py`). One Session per request, shared by every service in it (so a status change and its history
  row commit together). Repositories use ORM queries only, no raw SQL. Services raise `AppError` subclasses from
  `errors.py`; the global handlers turn them into catalog codes.
- **Agent tools are an interface layer, like routes**: `agent/tools.py` → `ToolService` only (enforced by
  `testToolBoundaries.py`). `ToolService` only passes calls on; rules live in the entity services. The agent reads
  through its own MySQL account (`agentEngine`), so MySQL refuses writes and personal columns even if code goes wrong.
  Behaviour tests still use the normal test session: a second connection can't see the rolled-back fake data.
- **MCP server is another interface layer**: `api/mcpRoutes.py` → `mcp/mcpServer.py` (protocol only, plain
  functions) → `LookupTools` from `dependencies.getMcpTools`. A new tool goes in `TOOL_REGISTRY` + `LookupTools`;
  MCP picks it up with no change. Tool failures are `isError: true` results (the ToolError JSON), only broken
  messages get JSON-RPC errors. `getMcpTools` keeps the loaded policy funnel in `mcpPolicyFunnel`, like AgentService.
- **Models**: attributes camelCase, columns snake_case via `mapped_column("snake_name", ...)`. Enum columns are
  `SqlEnum(X, values_callable=getValues, native_enum=False, length=N)` (the DB stores plain VARCHAR values).
- **Tests**: no copied fake repository classes. Tests use the real repositories on MySQL with made-up rows
  (`tests/fakeData.py`: `CUS900`, `EMP900`, `CMP900`–`CMP903`) inside a transaction that is rolled back. Forced
  failures replace one method on a real instance. `tests/unit/`, `tests/integration/`, `tests/rag/`.
- **RAG layout**: imports only go downward:
  `config` ← `ragTypes` ← `providers` / `chromaStore` ← stages (`policyChunker`, `bm25`, `biEncoder`,
  `lateInteraction`, `crossEncoder`, `contextBuilder`, `generators`) ← `pipeline` ← `checks`, `services/ragService.py`,
  tests. Stages never import each other; only `pipeline.py` knows the order. `PROVIDER` is in `config.py`.
  Lines changed from the original RAG-Test copy are tagged `# App:`.
- **RagService** is one shared instance (`dependencies.ragService`), unlike the per-request services: it holds the
  jobs and the loaded models. One worker thread = a queue of one question at a time.
- **Specs**: `Requirements documents/` is the authority. `specs/` holds the feature design, error catalog
  (`specs/error_catalog.md`), logging rules (`specs/logging_requirements.md`) and `specs/agent/`.

## 5. Decisions already made

- **RAG provider OpenAI** (`text-embedding-3-small`, `gpt-6-luna`, `reasoning_effort="none"`, no temperature):
  the local Ollama stack froze the 8 GB Mac. Each provider has its own Chroma collections (1536 vs 768 numbers).
  The local provider still works (`PROVIDER = "local"`).
- **RAG route**: polling (not streaming), models load on the first question (not at startup), extra questions wait
  in a queue (not 409). The question is never logged (no complaint narrative in logs).
- **RAG split**: no re-export file for the old `app_modular_rag.py`; importers name the real module. Chroma opening
  and the "missing chunks" check live in `chromaStore.py`; `index` stays on the bi-encoder classes.
- **Tests**: no copied fake repositories (see section 4). No fake Ollama/LLM either: model tests use the real thing,
  behind the `rag` marker, run only with the user's OK. Open with the coach: 3.1.2/3.4.1 say "fake repositories".
- **CI**: no OpenAI key in CI (the `rag` marker stays deselected), Python 3.13, no deployment.
- **Agent (agreed in discussion, 2026-11-16/17)**: all agent tools are read-only. The agent returns a draft
  recommendation; the workflow saves it as a `recommendation` row linked to the analyst's `investigation`
  (`investigation.analyst_id` is NOT NULL, so investigations belong to a human). The agent never reads or writes
  `audit_log`; the tool layer writes audit rows about it. Service requests: read only those of the complaint's
  customer. Open questions: `audit_log.performed_by` must be an employee id (suggested: a system employee row for the
  agent, with the launching analyst in `details`); what goes in `recommendation.confidence_score`.
- **Agent build (user's answers, 2026-11-19)**: LangChain chat models + own loop (rejected: langgraph = new
  dependency; raw SDKs = two adapters). Provider per request, default `DEFAULT_PROVIDER = "openai"`. Endpoint takes
  analystId; the workflow (not the agent) reuses/opens the investigation (rejected: require an existing one; take
  investigationId). No schema change: labelled text + 0–100 confidence (rejected: JSON in the column; ALTER TABLE).
  202 + polling (rejected: waiting POST). `RecommendationDraft.confidenceScore` moved from 0–1 to 0–100.
  Citations are by `chunkId` (`PolicyChunk.number` restarts at 1 on every search, so it can't be cited).
- **Cost guardrails (user asked for strong limits)**, all in `agent/agentConfig.py`, checked BEFORE each model call
  with the worst case (estimated input at 3 chars/token + `MAX_OUTPUT_TOKENS`): 10 model calls, 1,500 output tokens
  a call, 4,000 chars per tool output, 60,000 tokens a run, **$0.10 of OpenAI a day** (`DAILY_OPENAI_BUDGET_USD`,
  persisted in `agent/openaiUsage.json`, survives restarts; a broken file counts as used up), 5 queued jobs, 60 s
  timeout, 1 retry. Prices per 1M tokens in `OPENAI_PRICES_PER_MILLION` (user's pricing table, 2026-11-19:
  gpt-6-luna $0.10 in / $0.50 out / $0.01 cached); an unpriced model is refused. Cached input is counted at the full
  price (over-counts, on purpose). Estimated: ~$0.004 a typical run, $0.012 max a run (45k in + 15k out).
  POST refuses an OpenAI run when today's remainder is below that max. Each job shows `run.costUsd`.
  Not counted: the embedding call of each `searchPolicies` (text-embedding-3-small, not in the price table).
- **Feature 001 rules still in force**: customer-facing intake is a separate feature; phone complaints only with a
  written transcript; unauthorized access and self-approval are zero tolerance; urgency thresholds are project
  rules, not real bank policy.
- **2.4.1**: rows missing key fields, with a non-ISO date or a duplicate id are skipped; keep the script short and
  plain (the user rejected a polished version as "too AI-generated").

## 6. Next steps

1. **API-only switch (pushed)**: the user is installing a fresh t3.small (2 GB) from the step-by-step guide given
   2026-12-09 (swap, uv Python 3.13, MySQL 8.4 repo, `requirementsAws.txt`, seed, agent grants, systemd). Then ask
   one RAG question there and compare the sources with the Mac's. Build the Dockerfile once, then commit it or drop it. Check PR #5's CI.
   **MCP server + approval loop**: PR #5 open. With the user's OK, run `pytest -m agent tests/agent/testAgentWithModel.py -k "Rejected and openai"`
   once to see a real revision. Then try a real client: `claude mcp add ...` (section 3) or the MCP Inspector.
2. **Check CI on `main`**: PR #4 was merged 2026-11-24; look at the Actions tab for the first real Tests run
   (likely trouble: MySQL health check, CPU torch install, first Hugging Face download). `pytest -rs` must show
   **no skipped DB tests**. Still open: the debug print `Chunk id: …` in `load_or_build_chunks`.
3. **With the user's OK**: `pytest -m rag` once to confirm the split didn't change behaviour (look for
   `bi_encoder: 78 already stored, embedding 0`), and the first `testRetrieval.py` run.
4. **The user applies `app/database/agentAccess.sql`**, then run `pytest tests/agent/testAgentDatabaseAccess.py`:
   all should pass. If `getCustomer` fails there with a column error, a query is asking MySQL for `email`/`phone`.
   CI has no agent account (those tests skip); the seed could create it later.
5. **Week 5, in order**: get the missing inputs from the coach (section 2) → finish `agent_spec.md` with the feedback
   above + write `plan.md` and `tasks.md` (5.1.1) → `tool_error_matrix.csv` from `NEXT_STEPS` in `agent/tools.py`
   (5.1.2) → with the user's OK, run `pytest -m rag tests/rag/testSearchPoliciesTool.py` (5.2.1 evidence) →
   the agent itself (5.2.2): **built 2026-11-19**, see next step.
6. **With the user's OK, first real agent runs**: `-k "local and CMP001"` first (free), then OpenAI. Check the
   trace, the token counts and `costUsd` (tune the budgets in `agentConfig.py`), and whether qwen3 4B calls tools reliably.
   Copy `tests/agent/results/agent_traces.json` (gitignored) to where the 5.2.2 brief wants it.
7. **Open questions on the tools**: the DB policies (`POL001`…, short stubs) and the RAG policies (`KB-001`… .docx)
   are different sets, so a RAG citation can't be opened with `getPolicySection`; `confidenceScore` scale (0–1 for
   now); authorization (5.4.1) is not done: any caller can ask about any complaint id.
8. **Later**: 5.4.1 — the agent route doesn't check that the analyst is the complaint's assigned
   analyst; the agent doesn't write `audit_log` yet (needs the system-employee decision). RAG camelCase rename as its own commit; Exercise 3.3.1 transactions; the missing routes (section 2);
   regenerate the stale `evidence/` files; 2.4.1 PR.

## 7. Traps

**Running things**
- **Never run model-backed code without asking**: `pytest -m rag`, `python -m RAG.pipeline`, `RAG.checks`,
  `build_funnel`. With OpenAI it costs money; with Ollama it can freeze the 8 GB Mac. The user works in parallel.
- Run the RAG **as a module from `app/`** (`python -m RAG.pipeline`); the files import `database.*` and
  `RAG.*`, which only resolve with `app/` on the path.
- `pytest.ini` has `-m "not rag"` in `addopts`: `pytest tests/rag/testRagPipeline.py` alone deselects everything,
  add `-m rag`. Test files are camelCase, so `python_files = test*.py` is required.
- **Skips look green**: almost every DB test skips when MySQL is unreachable. Read the skipped count (`-rs`).
- Python 3.13 (CI) reads type hints eagerly: a class naming itself (`-> Candidate`) crashes with `NameError`
  without `from __future__ import annotations` at the top of the file (every `RAG/*.py` has it).
- Stop `uvicorn` with Ctrl+C, never Ctrl+Z (a suspended server keeps the port but never answers; fix with `fg`).
  Stopping it while a RAG job runs waits for the job. Importing `app.py` pulls in torch (~3 s), no model loads.
- In zsh, `echo ===TEXT` fails (`=` expansion); a loop over `"a b"` passes one argument.
- **`app/mcp/` has the same name as the official `mcp` package** (not installed). The app's folders have no
  `__init__.py`, so if anything installs that package (e.g. `langchain-mcp-adapters`), Python picks the package over
  our folder and `from mcp import mcpServer` fails at startup. Fix: rename the folder (e.g. `mcpServer/`).
- MCP has no auth, like the rest of the API: run it on localhost only. No `Origin` check either (browsers can't
  post JSON cross-site without a CORS preflight, which the app doesn't allow).
- **EC2 t3.micro**: full `requirements.txt` (torch) runs it out of memory and the instance stops answering SSH and
  Instance Connect (reboot from the console). Use `requirementsAws.txt` + `USE_LOCAL_MODELS=false`, a swap file,
  `--no-cache-dir`. `No matching distribution found for fastapi==0.162.0` there came from pip/Python setup, not the
  pins (still unexplained; the user's venv was 3.13). Never install the requirements with the PyTorch `--index-url`.
- Commit messages need a **blank line** after the subject, or `git log --oneline` shows the body as the subject
  (happened 2026-11-24, fixed before pushing).

**Database and models**
- The course DB is **not** the `data-model.md` schema: it uses `priority` (not `urgency`), `new_status`,
  `history_id`, `request_id`, etc. Write SQL and models from the real tables (`sqlalchemy.inspect(engine)`).
- `account.opened_date` is NOT NULL and now mapped: every `Account(...)` in tests and seeds must set `openedDate`
  (the CI seed does since 2026-11-17).
- Fake data for the tool tests lives in `tests/agent/testTools.py` (`ACC900`, `CMP990`, `SRQ900`…), not in
  `tests/fakeData.py`: don't add complaints to `fakeData.py`, other tests expect the next new id to be `CMP904`.
- Ids sort as text: `"CMP999" > "CMP1000"`, so id generation repeats `CMP1000` after 999. Lookups are
  case-insensitive (`cus001` finds `CUS001`). Rolled-back inserts still use up AUTO_INCREMENT numbers.
- `ComplaintRepository.updateStatus` (ORM `update()`) also changes the loaded object: read the old status first.
- Testing code that commits: `conn = engine.connect()`, `outer = conn.begin()`,
  `Session(bind=conn, join_transaction_mode="create_savepoint")`, then `outer.rollback()`. Never check a test's
  write from a separate `Session(engine)`; it can't see the uncommitted outer transaction. The integration seed
  must be `commit()`ed (releases a savepoint) or a test's rollback after an error wipes it.
- `audit_log.performed_by` is a foreign key to `employee`: agent runs store the launching analyst there and say
  "investigation agent, launched by the analyst" in `details`.
- `audit_log` ids jump (41 after 10 rows): rolled-back test inserts use up AUTO_INCREMENT numbers.

**Errors and logging**
- `AppError` inherits from `ValueError`: an `except ValueError` in a route swallows catalog errors. Don't add any.
- The catch-all 500 lives in `correlationMiddleware.py` (an `Exception` handler runs outside the middleware: no log
  line, no header). Handlers pass the error code to the middleware via `request.state.errorCode`.
- Never log `str(e)` for DB errors (`IntegrityError` text contains the inserted narrative).
- Tests using `app.dependency_overrides` must reset them, or the override leaks into the next test.
- Pylance shows 5 errors on `app.py` lines 27–31 (`add_exception_handler` typing). Harmless, they predate the RAG.

**RAG**
- The chunk cache `app/RAG/chunks/chunks_docx.json` is not rebuilt when policies, the manifest or chunk settings
  change: delete it (and rebuild the Chroma collection, which keeps old ids).
- `build_splitters` loads a model: build it once (it is, in `PyDocxChunker.load`), never in a loop.
- `pipeline.py` imports `checks` only inside `__main__` (`checks.py` imports `pipeline`; top level would be circular).
- The "langchain-community is being sunset" filter must stay above the `BM25Retriever` import in `bm25.py`.
- `import docx` / `docx.Document(...)`, never `from docx import Document` (it shadows LangChain's `Document`).
- `bm25_k` (100) is larger than the corpus (78), so BM25 keeps everything. A setting, not a bug.
- RAG jobs are in memory: a restart (or `--reload` on save) loses them, and old `jobId`s return 404.
- Don't `pip install` the RAG packages plainly: chromadb drags opentelemetry versions; pin with a constraints file.

**Agent**
- A `provider: "local"` run still calls OpenAI for `searchPolicies` embeddings: the policy search follows the RAG's
  own `PROVIDER` in `RAG/config.py`, not the agent's provider. It also needs `OPENAI_API_KEY`.
- `loggingConfig.logFields` is an allow-list: a new `extra={...}` field is silently dropped until added there.
- `pytest -m agent ...` overrides the `-m "not rag and not agent"` in `addopts` (the last `-m` wins).
- OpenAI refuses a conversation where an assistant tool call has no ToolMessage answer: the loop answers every
  call in a response, even the ones after `submitRecommendation`.
- First real run (local, CMP001, 2026-11-19): the agent worked (5 tools, valid draft, 11.8k tokens), then the job
  failed with `DetachedInstanceError`: `runJob` read `recommendation.recommendationId` after the `with` session
  closed, and `commit()` had expired it. Fixed in `AgentService.saveResult` (ids read inside the `with`), covered by
  `testAFinishedRunIsSavedAndTheJobIsDone`. Rule: never read ORM attributes after commit + close.
  The generic "check the model provider" error hides causes like this: read `errorType` in the log line.
- `POST /agent/investigations` answers `queued` with no draft: the draft only appears in GET (the user thought no
  recommendation was drafted; REC012/013 were there). Use `/agent/recommendations` to get the draft in one call.
- A default argument is read once when the file loads: `timeoutSeconds=agentConfig.WAIT_SECONDS` would ignore a
  later change of the setting, so it is read inside the method.
- A test that leaves a job in the worker queue must make it unable to call a model (`MAX_MODEL_CALLS = 0`) and
  `executor.shutdown(wait=True)` before teardown, or the job runs after the test on a closed connection.
- Agent jobs are in memory like RAG jobs: restart = old jobIds 404 (the saved recommendation stays).

**Other**
- `.gitignore` had no final newline once; check the end of the file after appending.
- 2.4.1: the course "complaints.csv" was really an Excel file (original kept as `data/complaints.xlsx`);
  `complaint_analysis_summary.md` is generated (edit the script), `failure_test_results.md` is hand-written.
