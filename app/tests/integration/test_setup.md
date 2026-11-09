# Integration test setup (Exercise 3.4.2)

_2026-11-02_

## What you need

- The project venv with pytest: `.venv/bin/pip install pytest` (from the project root). The app has no requirements file yet, so pytest is installed by hand.
- `app/secrets/.env.dev` with `DB_USER`, `DB_HOST`, `DB_PORT`, `DB_NAME` (the same file the app uses). Never commit it.
- The course MySQL database reachable from your machine. If it isn't, every integration test is **skipped** (not failed), so read the summary line.

## How to run

All commands run from `app/` (`pytest.ini` lives there):

```bash
cd app
../.venv/bin/python -m pytest tests/integration -v          # integration only
../.venv/bin/python -m pytest tests/unit -v                 # unit only, no database needed
../.venv/bin/python -m pytest                               # everything, incl. the older unittest files
REVERSE_ORDER=1 ../.venv/bin/python -m pytest tests/integration   # same tests, opposite order
```

## How the database stays clean

`tests/integration/conftest.py`, fixture `dbSession`, for **every test**:

1. Opens one connection and starts an **outer transaction** on it.
2. Creates the `Session` with `join_transaction_mode="create_savepoint"`. When the app calls `commit()`, it only releases a savepoint; the outer transaction still holds everything.
3. Seeds the minimum data (ids in the 900s so they never clash with course data):

   | Table | Rows |
   |---|---|
   | customer | `CUS900` (Retail) |
   | employee | `EMP900` (Analyst) |
   | complaint | `CMP900` OPEN, `CMP901` CLOSED, both for `CUS900` / `EMP900` |

4. Fixture `client` points the app's `getSession` dependency at that session (`app.dependency_overrides`), so the routes run against it.
5. After the test: `outerTransaction.rollback()`. The seed and everything the test wrote disappear.

So every test starts from the same data, and tests can run in any order or alone.

## Other fixtures

- `readDb(Model, id)`: reads a row fresh from the database (`expire_all()` first), used to assert what was really saved.
- `clientWithDatabaseDown`: the app's session points at `127.0.0.1:1`, where nothing listens → tests the 503 path.

## Things to know

- After a request that failed inside the database (e.g. unknown analyst → `IntegrityError`), call `dbSession.rollback()` in the test before reading again. The real app does the same thing implicitly when the request's Session closes.
- Rolled-back inserts still use up MySQL AUTO_INCREMENT numbers, so `complaint_status_history.history_id` will have gaps. Harmless.
- `app.dependency_overrides` is shared by the whole app: the fixtures reset it after every test. Do the same in any new fixture.
