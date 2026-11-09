# Untested risks and known gaps (Exercise 3.4.1 / 3.4.2)

_2026-11-02_

1. **Escalation indicators are not implemented, so not tested.** The 3.4.1 brief asks for them, but no code in `app/` decides escalation, and `testing_requirements.md` (which would define the rule) is not in the repo. Needs the rule from the coach before code and tests can be written.
2. **Id generation breaks after 999.** `get...LastId` sorts ids as text, and `"CMP999" > "CMP1000"`. Once `CMP1000` exists, the next create gets `CMP1000` again → duplicate primary key → 422. Same for `CUS` and `EMP`. The unit test only proves `CMP999 → CMP1000`; the sort lives in the repository and is not tested.
3. **Two creates at the same moment get the same id.** Both read the same "last id" before either saves. Not tested (needs concurrent requests).
4. **The assigned analyst does not have to be an Analyst.** `EmployeeService.isAnalyst` exists and is tested, but `createComplaint` never calls it; any existing employee id is accepted.
5. **Transaction boundary (3.3.1 not done).** `ComplaintStatusHistoryService.addComplaintStatusHistory` commits by itself. Today both writes share one Session, so they still commit together, and the integration test `testUnknownEmployeeIs422AndStatusIsNotChanged` shows a failed history insert leaves the complaint unchanged. A future change that gives the history service its own Session would silently break this.
6. **Case sensitivity differs between fakes and MySQL.** The fakes are case-sensitive; MySQL's default collation is not, so `GET /customers/cus900` finds `CUS900` on the real database. Unit tests can't show this; no integration test covers it.
7. **No email or phone validation.** `CustomerService.createCustomer` still has `# Check email` TODOs; any string is accepted.
8. **Routes not covered because they don't exist yet:** GET one complaint, customer complaint history, `updateComplaintCategory` and `updateAssignedAnalyst` (service methods with no route; only the older unittest file covers them). `CustomerService.getCustomers` is still a stub.
9. **Integration tests need the course database.** If it is unreachable they are **skipped**, not failed, so a green run without the database proves nothing. Check the summary says `36 passed`, not `skipped`.
10. **Seed ids in the 900s are assumed free.** If real rows `CUS900`, `EMP900`, `CMP900`, `CMP901` ever exist, the integration fixture fails on insert.
11. **Time values are not asserted.** `receivedAt` and `changedAt` come from the app's clock (`datetime.now`), not the database's; tests only check they exist.
