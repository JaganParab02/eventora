# Eventora verification report

## Submission recheck, 13 December 2026

The local recheck on Windows used the project virtual environment, Node 22.22.2, and the dedicated PostgreSQL test service. The first backend attempt hit connection errors while Docker Desktop was starting. After the test service became healthy, the rerun passed all 45 tests with zero failures, errors or skips and covered 413 of 425 application statements (97.18%). The existing Starlette/AnyIO deprecation warning remained. Sanitized recheck XML was saved locally. The linked XML below is the original 12 December evidence.

All 14 frontend tests passed after a clean install. Lint, typecheck, production build, Alembic drift detection and `pip check` passed. `npm audit` reported zero vulnerabilities at the time of the recheck. Both Playwright browser journeys passed against the isolated PostgreSQL test database.

## Final local checks, 12 December 2026

Windows, Python 3.11.9, PostgreSQL 17.7, Node 22.22.2, npm 10.9.7. The backend fixtures migrated a new schema in the dedicated test database and exercised concurrent writes on independent connections.

| Check | Result |
|---|---|
| Backend pytest with JUnit and statement coverage | 45 passed, zero failed or skipped, 413 of 425 application statements covered (97%). One upstream Starlette/AnyIO deprecation warning. |
| React behavior tests | 14 passed |
| Frontend tooling | npm ci, lint, typecheck and production build passed. npm audit reported zero vulnerabilities after updating React Router, Vite, Vitest, typescript-eslint and the lockfile. npm still warns about deprecated ESLint and whatwg-encoding versions. |
| Edge browser against Vite, FastAPI and PostgreSQL | Customer and administrator journey passed at both 390 and 1280 pixels |
| Fresh clone at f8cc25f | Created new credentials, Python venv and project-scoped PostgreSQL volume. Applied migrations through 0003, installed frontend dependencies, built the SPA, and received HTTP 200 from the API health endpoint and frontend. Alternate local ports avoided disrupting existing services. Removed the rehearsal database after verification. |
| GitHub Actions | The hosted workflow passed for commit `8cba2434d03ed2e20da44f46910c56611fbb8b0e`. It verified migrations, backend regression, frontend tests, lint, typecheck, build and Chromium browser journeys. [CI run 48977688826](https://github.com/JaganParab02/eventora/actions/runs/48977688826) |

Run `npm ci`, `npm audit`, `npm run test -- --run`, `npm run lint`, `npm run typecheck` and `npm run build` from frontend. The CI workflow parsed locally and its three action references were checked against their release tags. Alembic reported no schema drift and pip check found no broken dependencies.

The new boundary regression moves the clock to the event start immediately after PostgreSQL acquires the event lock. The booking returned 409 with the original five seats and zero bookings. Screenshot capture also checked the stored booking total in the running browser.

Run `python -m pytest -q --cov=app --cov-report=term-missing --cov-report=xml:../docs/coverage.xml --junitxml=../docs/backend-tests.xml` from backend with the project environment active. The saved XML reports omit the workstation hostname and replace the local coverage source directory with a repository-relative path. [JUnit results](backend-tests.xml) · [Coverage](coverage.xml)

## Phase 2 baseline

The local PostgreSQL integration suite uses the Compose test service and an isolated schema per run. The backend suite passed 35 tests, including the three Phase 1 health/CORS checks. One upstream Starlette/AnyIO deprecation warning remains. Coverage was not measured.

All three migrations applied to a fresh schema and repeated upgrade succeeded. Development reported 0003 (head) and Alembic detected no new upgrade operations. The committed revision row and cluster identity survived a development service restart. No development user, event or booking was created for verification.

See the [requirements matrix](REQUIREMENTS.md) and the [Git commit history](https://github.com/JaganParab02/eventora/commits/main/) for the regression coverage and per-slice evidence.

## Phase 3

44 backend tests passed on PostgreSQL with 97% application statement coverage, including 100% of app/bookings.py. Competition for five seats produced one winning booking, simultaneous cancellations restored seats once, and concurrent booking/add/cancel operations preserved the expected seat balance. Tests synchronized independent database connections immediately before their event lock statements. Injected write failures verified transaction rollback. Frontend regression, lint, typecheck and build passed. The existing Starlette/AnyIO deprecation warning persists.

## Phase 4

The browser suite passed at 390×850 and 1280×850 in headless Microsoft Edge. Each run used the authentic React and FastAPI servers, a CLI-provisioned administrator, a browser-registered customer and an isolated schema on the disposable PostgreSQL service. The suite exercised creation, metadata editing, sold-out state, seat addition, search, booking, active-booking deletion conflict, cancellation, restored inventory and deletion. Both viewports passed the horizontal-overflow assertion.

From the checkout root, start Compose, install backend/requirements-browser.txt into the project venv, and run `npm.cmd --prefix frontend ci`. Leave port 5173 available. On hosts without Edge, install Chromium with `python -m playwright install chromium` in the project venv. Run `python -m pytest -q backend/tests/browser_journeys.py`. The Phase 4 backend regression suite passed 44 tests with one upstream warning.
