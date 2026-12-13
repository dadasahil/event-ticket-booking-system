# Test Report

> Historical report from 2026-12-12. Its 96-test result predates the current 104-test suite and is superseded by [`../test-report/test-results.txt`](../test-report/test-results.txt).

Date: 2026-12-12

## Results

| Check | Result |
|---|---|
| Backend Pytest suite | 96 passed in 52.43 seconds with `POSTGRES_TEST_DB_NAME=ticket_booking_test`; 1 deprecation warning |
| PostgreSQL integration module | 12 passed in 7.82 seconds against PostgreSQL 19 |
| PostgreSQL Alembic migrations | Upgrade, downgrade to base, and re-upgrade passed on the isolated `ticket_booking_test` database; `ticket_booking` remains at revision `6a74d923e1f0` |
| Live FastAPI health endpoint | `GET /api/health` returned HTTP 200 and `{"status":"ok"}` |
| SQLAlchemy connection/session | Connected as `ticket_app` to `ticket_booking`; query and session lifecycle succeeded |
| Frontend Vitest suite | 21 passed in 25.60 seconds |
| Frontend production build | Passed with Vite 6.4.6; 59 modules transformed in 15.17 seconds |
| `git diff --check` | Passed |

The backend suite emitted one Starlette deprecation warning related to the installed `httpx` test-client integration. It did not fail any tests. The PostgreSQL tests ran only against `ticket_booking_test`, where each module run creates and removes its own temporary schema. No destructive migration command or test ran against `ticket_booking`.

The frontend tests cover public event discovery, category deep links, event details, booking, account flows, and administrator event management. The tests use mocked HTTP responses; they do not replace manual testing against a live service.

The login, logout, event discovery, and admin dashboard screenshots are in `docs/screenshots/`. The admin capture used a temporary account in the local SQLite preview database; that account was deleted after the screenshot was taken.

## Limits of this run

- PostgreSQL was tested on the local Windows machine only; a hosted/production PostgreSQL server and its backup, monitoring, and access-control setup have not been verified.
- `backend/.env` is Git-ignored and contains the local connection settings. Password values are intentionally not recorded in this report.
- The Google sign-in code and additive migration are present, but the automated suite has no dedicated Google credential verification or Google account-linking tests. No real Google account sign-in was exercised in this test run.
- Frontend tests and production build results are carried over from the earlier frontend verification; they were not rerun during this database-only task.
