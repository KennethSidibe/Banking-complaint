# Banking Complaint Investigation Assistant Constitution

## Core Principles

### I. Synthetic Data & Secret Hygiene (NON-NEGOTIABLE)

- All customer, account, transaction, complaint and policy data used anywhere in the project
  (seed data, tests, prompts, examples, screenshots, demos) MUST be synthetic or explicitly
  approved for training use. Real personal or banking data MUST NOT enter the repository.
- Secrets (API keys, tokens, passwords, connection strings) MUST NOT be committed. They are
  supplied through environment variables, and every variable name MUST be documented in
  `.env.example`.

**Rationale**: The project is a training exercise simulating a regulated domain; leaking real
data or credentials would be a genuine harm regardless of the exercise's fictional bank.

### II. Human Authority Over Sensitive Decisions (NON-NEGOTIABLE)

- The assistant supports the Complaint Analyst's professional judgment; it MUST NOT replace the
  analyst or make final high-risk decisions.
- Final approval, compensation, fee reversal, fraud/security outcomes and any legal or
  regulatory judgment MUST be made by a responsible human (Analyst or Supervisor/Reviewer).
- The system MAY summarize evidence and recommend a route, but MUST NOT silently approve,
  execute or communicate a sensitive action.
- High-priority, Critical, ambiguous or sensitive cases MUST be routed to human review
  according to the project escalation rules.
- Compliance or specialist functions MAY appear as escalation destinations but MUST NOT be
  simulated as autonomous AI decision-makers.

**Rationale**: Complaint outcomes affect customers financially and carry regulatory weight;
accountability must rest with a person who can be identified in the audit trail.

### III. Evidence Provenance & Separation

- Every piece of information shown to an analyst or reviewer MUST be labelled as exactly one of:
  **verified fact** (from structured records), **retrieved policy evidence** (from approved
  documents, with citation), **system-generated analysis**, or **human decision**.
- Retrieved policy evidence MUST carry a citation: source ID, title, version, effective date and
  section.
- Generated content MUST NOT be presented as a policy citation or as a verified fact.
- Recommendations MUST state which evidence supports them and what remains unknown.

**Rationale**: A reviewer can only understand, challenge and approve an outcome if they can see
where each claim came from.

### IV. No Invention; Preserve Uncertainty

- The customer's original complaint narrative MUST be stored and displayed unchanged.
- Extraction MUST NOT invent missing values (identifiers, dates, amounts, authorization
  statements). Absent facts are recorded as missing.
- When a required fact is missing, the outcome MUST be an explicit **Needs information** state
  with a request for the missing fact or a route to manual triage — never a guess.
- When a complaint is ambiguous or spans categories, the system MUST preserve that uncertainty
  (e.g. multiple candidate categories, confidence) and route to human review rather than force a
  single label.
- Risk indicators MUST be explicit flags derived from stated facts; the system MUST NOT infer
  intent or liability.

**Rationale**: A confident wrong answer is worse than a clearly stated gap in a domain where
decisions move money and trigger escalations.

### V. Right Technique for Each Kind of Information

- **Structured operational facts** (customers, accounts, complaint status, dates, counts,
  service requests) MUST be obtained via SQL, repositories or deterministic APIs — never via a
  language model.
- **Approved unstructured guidance** (procedures, escalation matrix, fee guidance, support
  guides) MUST be obtained via RAG retrieval with metadata and citations.
- **System actions** (create/update case, retrieve record, route approval) MUST go through a
  typed API or MCP tool with authorization checks.
- Classification and urgency MUST be computed by defined, deterministic rules wherever rules
  exist (see Domain & Technical Constraints); model-based classification MAY assist only where
  no rule applies and MUST expose its uncertainty.
- An agent MAY be introduced only when the workflow benefits from selecting among approved
  tools, maintaining state or coordinating several bounded steps; the justification MUST be
  documented in the plan.

**Rationale**: Exact facts need exact sources; generative components are reserved for what they
are good at, which keeps outcomes reproducible and testable.

### VI. Auditability & Traceability

- Every complaint MUST have a unique, stable identifier (format `CMP-YYYY-NNNNN`) that links its
  workflow, evidence and audit events.
- Every status change MUST be written to a time-ordered complaint status history.
- Every request, approval, rejection, denial or change of an action MUST produce an audit event
  recording who, what, when, the evidence referenced, and the reason.
- Denied or unavailable actions MUST yield a clear state, reason and next step — never a silent
  failure.
- Requirements, specs, tasks and code MUST be traceable to user stories and to the requirements
  documents; commits MUST be small and descriptive.

**Rationale**: Complaint handling today is "difficult to audit"; fixing that is a core purpose of
the solution, not an afterthought.

### VII. Least Privilege & Secure Data Access

- Complaint and customer information MUST be accessible only to authorized roles (Customer for
  their own submission, Complaint Analyst, Supervisor/Reviewer, Admin).
- Every component, tool and database account MUST hold only the permissions it needs.
- All SQL MUST be parameterized; string-concatenated queries with user input are forbidden.
- Policy documents carry an access label, and retrieval MUST respect it.

**Rationale**: Banking complaints contain sensitive personal and financial context even when
synthetic; the project must practise the controls a real deployment would require.

### VIII. Test-Verified, Reproducible & Observable

- Business rules (validation, classification, urgency, escalation) MUST have automated tests
  covering **normal, boundary, denied and dependency-failure** scenarios. Urgency thresholds
  MUST be tested at their exact boundaries (e.g. CAD $499.99 / $500 / $2,499.99 / $2,500).
- The SQL schema and seed data MUST be recreatable from scratch by a single documented command,
  and core queries MUST return expected, checked results.
- Prompt-based components MUST be tested against versioned example sets, with documented
  failure categories, and case-level evaluation evidence MUST be preserved.
- Python utilities MUST validate input, handle errors explicitly and use structured logging
  rather than `print` for operational output.

**Rationale**: The Sprint 1 Definition of Done requires the work to be reviewed and demonstrable;
reproducibility and observability are what make that possible.

## Domain & Technical Constraints

**Definition of a complaint**: an expression of customer dissatisfaction with a banking product,
service, transaction or interaction that expects investigation, explanation, correction or
another response. A **service request** asks for routine action without alleging
dissatisfaction; specs and data models MUST keep the two distinct.

**Complaint categories (controlled taxonomy)**: Fees; Card or transaction dispute; Digital
banking; Service quality; Mortgage servicing; Account access. Additions require a constitution
or spec amendment, not ad-hoc labels.

**Lifecycle stages**: Intake → Triage → Investigation → Recommendation → Approval → Response and
closure. Every feature spec MUST state which stage(s) it serves.

**Roles**: Customer, Complaint Analyst, Supervisor/Reviewer, Compliance/specialist (escalation
destination only), Admin.

**Core entities**: Customer, Account, Complaint, Complaint status history, Service request,
Policy document and chunk metadata (source ID, title, version, effective date, section, access
label), Approval/audit event.

**Urgency rules** (project rules, not regulatory or bank policy):

| Condition | Urgency |
|---|---|
| Immediate safety risk, active account takeover, repeated unauthorized activity, or customer unable to secure access | Critical |
| Amount ≥ CAD $2,500, or ≥ CAD $1,000 with an explicit unauthorized/fraud indicator | High |
| Amount CAD $500–$2,499.99 with no critical indicator | Medium |
| Amount < CAD $500 with no unauthorized-use, vulnerability or repeat-impact indicator | Standard |
| Required amount, transaction identity or authorization statement missing | Needs information |

Critical and High MUST route to human review. Rules are evaluated from most to least severe;
the first match wins.

**Technology**: Python for utilities and services; a relational SQL database for structured
data; RAG over approved documents and typed APIs/MCP tools in later sprints. Specific libraries
and database engine are decided in each feature's plan and MUST be recorded there.

## Development Workflow & Quality Gates

- **Spec-driven flow**: work proceeds `/speckit-specify` → `/speckit-clarify` (when ambiguous)
  → `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`. Code without an approved spec and
  plan MUST NOT be merged.
- **User stories** follow "As a <role>, I want <capability> so that <benefit>", carry a
  priority, and have acceptance criteria that are testable (observable pass/fail).
- **Constitution check**: every plan MUST include a check against Principles I–VIII and justify
  any deviation in a complexity/exception note.
- **Sprint 1 Definition of Done**: complaint problem statement, personas, initial backlog,
  acceptance criteria, SQL schema, seed data, validated query pack, Python setup utility and
  SQL/RAG decision matrix are complete, reviewed and demonstrable; each consultant can explain
  their contribution and how Sprint 1 supports later API, RAG and agentic work.
- **Branches & commits**: work happens on feature branches, merged to `main` via reviewed pull
  request; commits are traceable to a story or task ID.
- **Documentation**: README and `HANDOFF.md` MUST stay current with how to run, test and
  recreate the database.

## Governance

- This constitution supersedes other project practices. Where a spec, plan or task conflicts
  with it, the constitution wins until amended.
- **Amendments** are made via `/speckit-constitution`, MUST include a Sync Impact Report, and
  MUST be reviewed by the team (and coach where the change affects scope) before merging.
- **Versioning** follows semantic versioning: MAJOR for removing or redefining a principle;
  MINOR for adding a principle or materially expanding guidance; PATCH for clarifications and
  wording.
- **Compliance review**: every pull request and every `/speckit-plan` and `/speckit-analyze` run
  MUST verify compliance with the Core Principles. Non-negotiable principles (I, II) admit no
  exceptions.
- The supplied project specification and coach decisions remain authoritative on exercise scope;
  if they change, this constitution MUST be amended to match.

**Version**: 1.0.0 | **Ratified**: 2026-10-19 | **Last Amended**: 2026-10-19
