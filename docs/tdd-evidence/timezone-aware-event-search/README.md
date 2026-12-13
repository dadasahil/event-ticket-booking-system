# TDD Evidence: Timezone-Aware Event Search

This folder records a newly performed TDD exercise for validating event-search date filters. It demonstrates this focused change only; it is not evidence that the entire project was historically developed using TDD.

## Requirement

The project's event-search requirements call for validating date ranges. The existing README also documents that dates sent to the list and search endpoints include a timezone offset. Before this exercise, the search endpoint accepted timezone-free `date_from` and `date_to` values even though event creation and updates reject timezone-free event timestamps.

## Scenario and test

`backend/tests/test_events.py::test_event_search_rejects_timezone_naive_date_filters` sends a timezone-free date through the real `/api/events/search` API, once as `date_from` and once as `date_to`, and expects HTTP 422. It uses the existing SQLite API test fixture.

## RED — 2026-12-13

The test was added before the application change. The focused run failed in both parameter cases because the API returned HTTP 200 rather than HTTP 422. The fixture and SQLite database initialized successfully. Full command and output are recorded in [`red-test.txt`](red-test.txt).

## GREEN — 2026-12-13

`backend/app/services/event_service.py` now rejects a supplied search date if it has no timezone offset by raising `ValueError`. The existing route converts that error to HTTP 422. The same focused test then passed both cases. The complete event API test file also passed. Exact commands and outputs are recorded in [`green-test.txt`](green-test.txt).

## REFACTOR

The validation uses a short loop over the two optional date filters. Review found no justified refactor; no refactor-only change or test was made, and `refactor-test.txt` is therefore not included.

## Git evidence and limitations

The RED/GREEN evidence was captured before the exercise commit existed. The corresponding commit hash is reported in the task handoff and is available from Git history. The tests use SQLite and do not independently verify PostgreSQL behavior. No migration or database configuration change was made.
