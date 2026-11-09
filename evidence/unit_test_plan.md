# Unit test plan (Exercise 3.4.1, step 1)

_2026-11-02. Services only, every repository faked (`app/tests/unit/conftest.py`). `testing_requirements.md` was not provided, so the cases come from the brief, `exercices/domain_model_requirements.md` and `specs/error_catalog.md`._

| Area | Happy | Boundary | Failure | File |
|---|---|---|---|---|
| Status transitions | each of the 3 allowed moves changes the status and writes exactly one history row; who/comment kept; text value accepted | all 13 other pairs, incl. same status → same status; first history row must be OPEN | unknown status text (`DELETED`, `open`, `""`); missing complaint; no `changedBy` → nothing saved | `testComplaintStatusRules.py` |
| Complaint creation | starts OPEN, saved, OPEN history row by the analyst; priority optional | next id after `None`, `CMP009`, `CMP099`, `CMP998`, `CMP999`; empty table → `CMP001`; empty list → `[]` | empty / whitespace text; **missing customer**; no analyst → nothing committed; missing complaint | `testComplaintCreation.py` |
| Customer | found; created with next id; email change saved | next id after `None`, `CUS009`, `CUS099` | missing customer (`NOPE`, `""`); email change on missing customer; update that hits no row | `testCustomerRules.py` |
| Employee | found; created; email saved; filter by role; none → `[]` | only the Analyst role is an analyst (all 4 roles) | missing employee; unknown role (`Boss`, `analyst`, `""`) | `testEmployeeRules.py` |
| Error catalog | every error class keeps its catalog code and status | – | – | `testErrorCatalog.py` |
| Escalation indicators | **not testable: the app has no escalation logic** (see `untested_risks.md`) | | | – |
