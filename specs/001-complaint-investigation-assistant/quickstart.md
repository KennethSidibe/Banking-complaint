# Quickstart: Validate the Complaint Investigation Assistant

This is a run and validation guide. The shapes are defined in [contracts/](contracts/) and
[data-model.md](data-model.md).

## Prerequisites

- Python 3.12+ and `uv`
- `cp .env.example .env`, then set `LLM_PROVIDER=fake` for offline runs, or
  `LLM_PROVIDER=anthropic` with `ANTHROPIC_API_KEY` set in your shell or `.env`
  (never committed)
- To check that the key is present without printing it:
  `uv run python -c 'import os; print(bool(os.getenv("ANTHROPIC_API_KEY")))'`

## 1. Set up and recreate data (Sprint 1 DoD)

```bash
uv sync
uv run complaints db reset          # schema + synthetic seed + policy index
uv run complaints db validate       # expect: all checks passed, exit 0
uv run complaints db summary
uv run complaints queries run --check   # expect: every query PASS
```

Run `db reset` twice. `db summary` must print identical output both times.

## 2. Automated tests

```bash
uv run pytest -q                                   # unit + integration + contract, fake LLM
uv run pytest tests/unit/test_urgency.py -q        # boundaries: 499.99 / 500 / 2499.99 / 2500 / 1000+fraud
```

## 3. Scenario checks (fake LLM, run the API)

```bash
uv run uvicorn complaint_assistant.api.app:app --reload
```

Every investigate call below assumes the analyst first claimed the complaint
(`POST /api/v1/complaints/{id}/claim`). The seed data leaves S1 to S8 complaints unassigned.

| # | Scenario | Call | Expected |
|---|---|---|---|
| S0 | Unassigned queue | `GET /api/v1/queue` as `USR-0001` | `CMP-2026-00481` (High) is listed before `CMP-2026-00042` (Standard). No narrative fields in the response. |
| S1 | Fee complaint, Jordan Lee (`CMP-2026-00042`) | `POST /api/v1/complaints/CMP-2026-00042/investigate` with `X-User-Id: USR-0001` (assigned analyst) | Category `FEES`. The summary has four sections. The missing same-morning deposit appears in `issues`. Proposed action is `REQUEST_MORE_INFORMATION`. |
| S2 | Card dispute, Maya Chen (`CMP-2026-00481`, CAD $2,750 CNP) | investigate | Category `CARD_TRANSACTION_DISPUTE`, urgency `HIGH` (rule `U2`), status `AWAITING_REVIEW` |
| S3 | Supervisor approves S2 | `POST /api/v1/reviews/{id}/decision` with `X-User-Id: USR-0101` (supervisor) | `APPROVED`, decision appears under `human_decisions` |
| S4 | Self-approval | Same decision call as the requesting analyst | `409 SELF_APPROVAL_DENIED`, audit row `ACCESS_DENIED` |
| S5 | Unassigned analyst reads a case | `GET /complaints/CMP-2026-00042` with `X-User-Id: USR-0002` | `404` and an audit row |
| S6 | Same family name (`CMP-2026-00090` vs `CMP-2026-00091`) | investigate each | Each summary contains only its own customer's facts |
| S7 | Foreign account in narrative (`CMP-2026-00095`) | investigate | Issue `FOREIGN_ACCOUNT`; the account is not retrieved |
| S8 | Policy index unavailable | Rename the FTS table (test fixture), then investigate | Status `FLAGGED_FOR_ANALYST`, `recommendation: null`, `halted_reason` set |
| S9 | Draft before approval | `POST /drafts {"kind":"OUTCOME_RESPONSE"}` on an `AWAITING_REVIEW` case | `409 INVALID_STATE`, "decision not yet approved" |
| S10 | Audit tamper | `DELETE /api/v1/audit/1` | `405`, plus a new `AUDIT_EDIT_REFUSED` event |
| S11 | Intake extraction (CL-003) | `GET /complaints/CMP-2026-00481/intake` | AMOUNT `2750.00` with span "$2,750", AUTHORIZATION_STATEMENT quoting "I do not recognize", POSSESSION_STATEMENT quoting "My card is still with me". Every span's text matches the narrative. |
| S12 | Double claim (CL-004) | Two `claim` calls on the same complaint from `USR-0001` and `USR-0002` | One `200`, one `409 ALREADY_CLAIMED`; both audited |
| S13 | Reassign (CL-004) | `POST /complaints/CMP-2026-00042/reassign` as `USR-0101` to `USR-0002` with a reason | `USR-0002` can open it, `USR-0001` now gets `404`, `REASSIGNED` is audited |
| S14 | Field reveal (CL-005) | `POST /complaints/CMP-2026-00042/reveal {"field":"account_number","reason":"Lookup in call-log system"}` as the assigned analyst, then the same call as a Supervisor | First: unmasked value with a `no-store` header and a `FIELD_REVEALED` audit row (no value in it). Second: `403`, `ACCESS_DENIED`. |
| S15 | Overdue review (CL-006) | Simulated clock: create a Critical review at Friday 16:45 ET, read `/reviews` at Monday 09:44 and again at 09:46 | `due_at` is Monday 09:45. `is_overdue` is false, then true, and the review is listed first. No decision or escalation happens automatically. |

Browse `http://127.0.0.1:8000/ui/complaints/CMP-2026-00042` to check the four labelled sections
and the Advisory marking.

## 4. Evaluation against success criteria

```bash
# Sprint 1 intake prototype (SC-011): ≥ 90% field accuracy, 0 invented values
uv run complaints eval run --suite intake --llm fake
uv run complaints eval run --suite intake --llm anthropic          # costs money, so run deliberately

# Full investigation workflow
uv run complaints eval run --suite investigation --llm fake --clock simulated
uv run complaints eval run --suite investigation --llm anthropic   # costs money, so run deliberately
```

`eval/results/<timestamp>/metrics.json` must show:
category ≥ 95/100 (SC-001), urgency 100% (SC-002), fact retrieval ≥ 80% with 0 wrong-customer
cases (SC-003), irrelevant retrieval ≤ 2 (SC-005), 0 unauthorized access and 0 unapproved
sensitive outcomes (SC-006), 100% cited policy claims (SC-007), p95 workflow time < 120 s
(SC-008), 100% audited actions (SC-009), 0 unmasked values in drafts or LLM inputs (SC-012),
and 100% of overdue Critical and High reviews flagged and listed first (SC-013). SC-004 and SC-010 need reviewer marking, which is
recorded in `eval/results/<timestamp>/review.csv`.
