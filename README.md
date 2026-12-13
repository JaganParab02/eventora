<div align="center">

# Eventora

**Discover events. Reserve your seats. Make memories.**

A full-stack event ticket booking system built with correctness, maintainability and test-driven development in mind.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-19-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![TDD](https://img.shields.io/badge/Development-Red--Green--Refactor-16803C?style=flat-square)

[![Verify Eventora](https://github.com/JaganParab02/eventora/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/JaganParab02/eventora/actions/workflows/verify.yml)

[![Backend tests](https://img.shields.io/badge/Backend_tests-45_passed-16803C?style=flat-square)](docs/TEST_REPORT.md)
[![Frontend tests](https://img.shields.io/badge/Frontend_tests-14_passed-16803C?style=flat-square)](docs/TEST_REPORT.md)
[![Statement coverage](https://img.shields.io/badge/Backend_statement_coverage-97.18%25-16803C?style=flat-square)](docs/coverage.xml)

[Screenshots](#screenshots) · [Features](#features) · [Architecture](#architecture) · [Getting started](#getting-started) · [API reference](#api-reference) · [Testing](#testing) · [My AI Usage](#my-ai-usage)

</div>

---

## Overview

Eventora is an event ticket booking application developed for the **Incubyte Software Craftsperson Apprenticeship — Event Ticket Booking System TDD Kata**.

The project addresses a deceptively simple problem: how to let multiple people reserve limited inventory without overselling tickets, preserve the original booking price when an event is updated, and restore seats exactly once when a reservation is cancelled.

A REST API backed by PostgreSQL supports the React and TypeScript frontend. Development is organized around small, test-first changes and explicit business rules.

> **Development status:** All five implementation phases are complete and verified. The assessment form was submitted on 13 December 2026 (owner-reported). The latest inspected public commit, [`3caefee`](https://github.com/JaganParab02/eventora/commit/3caefee6ef90f6cdb4ec094d9fffb850706831f7), passed [GitHub Actions](https://github.com/JaganParab02/eventora/actions/runs/49092686284). Hosted deployment is optional and has not been completed. See [My AI Usage](#my-ai-usage) for the conversation evidence status.

## Screenshots

### Event discovery

![Event discovery at desktop width](docs/screenshots/discovery-1280.png)

### My bookings

![Booking history showing the stored ticket total](docs/screenshots/bookings-1280.png)

The browser verification also captured [mobile event discovery](docs/screenshots/discovery-390.png) and [mobile booking history](docs/screenshots/bookings-390.png). All screenshots use synthetic test data.

## Features

| Customer | Administrator |
| --- | --- |
| Register and sign in | Sign in using a securely provisioned admin account |
| Discover upcoming events and search by filters | Create and update events |
| Select ticket quantity and reserve available seats | Add available seats |
| View personal booking history and stored totals | Delete eligible events while preserving booking history |
| Cancel eligible bookings and restore inventory | Receive clear feedback for inventory and deletion conflicts |

Both roles use a responsive React interface. Authentication, authorization and all inventory rules are enforced on the backend.

### Business rules

- Event codes are normalized to uppercase and must be unique.
- Booking quantities must be positive whole numbers and cannot exceed availability.
- Events that have already started cannot be booked.
- Exact decimal values preserve the original unit price and total.
- Only the booking owner can cancel a confirmed booking before the event starts.
- A second cancellation cannot restore seats again.
- Events with confirmed bookings cannot be deleted; soft deletion preserves historical records.
- Public registration cannot grant administrator privileges.

## Architecture

```mermaid
flowchart TD
    U["Customer / Administrator"] --> UI["React + TypeScript SPA"]
    UI -->|"REST / JWT bearer token"| API["FastAPI"]
    API --> AUTH["Authentication & authorization"]
    API --> EVENTS["Event management & search"]
    API --> BOOKINGS["Booking & cancellation"]
    AUTH --> DB["SQLAlchemy / psycopg"]
    EVENTS --> DB
    BOOKINGS --> DB
    DB --> PG[("PostgreSQL")]
    MIG["Alembic migrations"] --> PG
```

The React pages use a shared fetch client to call FastAPI. The backend uses focused route modules, Pydantic validation, SQLAlchemy models and request-scoped database sessions. PostgreSQL is the authoritative source of inventory and bookings.

### Data model

```mermaid
erDiagram
    USERS ||--o{ BOOKINGS : places
    EVENTS ||--o{ BOOKINGS : contains
    USERS {
        uuid id PK
        string email UK
        string name
        string password_hash
        string role
        datetime created_at
    }
    EVENTS {
        uuid id PK
        string event_code UK
        string name
        string venue
        string category
        datetime starts_at
        decimal ticket_price
        int seats_available
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }
    BOOKINGS {
        uuid id PK
        uuid user_id FK
        uuid event_id FK
        int ticket_count
        decimal unit_price
        decimal total_price
        datetime booked_at
        string status
        datetime cancelled_at
    }
```

### Why PostgreSQL?

Booking and cancellation use row-level locks (`SELECT ... FOR UPDATE`) and transactional writes to serialize competing inventory changes. Database constraints enforce unique identifiers, nonnegative inventory, valid booking quantities and price consistency. A failed transaction must not leave a partial reservation behind.

For example, if an event has five seats and two users concurrently request four and three seats, only one of those requests can succeed. The remaining inventory and event start time are checked while the event row is locked.

### Booking transaction

```mermaid
flowchart TD
    A[Authenticated booking request] --> B[Validate ticket quantity]
    B --> C[Lock event row]
    C --> D{Event upcoming and enough seats?}
    D -->|No| E[Return conflict without changing inventory]
    D -->|Yes| F[Deduct seats and store price snapshot]
    F --> G[Persist booking in same transaction]
    G --> H[Commit and return booking]
```

Cancellation follows the same event-first locking order, checks ownership and booking status, then restores seats and marks the booking cancelled in a single transaction. Repeated cancellations cannot restore seats twice.

### Technology stack

| Layer | Tools |
| --- | --- |
| API | Python, FastAPI, Pydantic, Uvicorn |
| Persistence | PostgreSQL 17, SQLAlchemy 2, psycopg, Alembic |
| Security | Argon2, PyJWT (HS256), role and ownership checks |
| Web | React 19, React Router, TypeScript, Vite, Tailwind CSS |
| Testing | pytest, HTTPX, pytest-cov, Vitest, React Testing Library, Playwright |
| Local infrastructure | Docker Compose, isolated development and test databases |
| CI | GitHub Actions |
| Version control | Git, descriptive test-first commits |

## Repository structure

```text
eventora/
├── backend/
│   ├── app/
│   │   ├── auth.py        # Registration, login and authorization
│   │   ├── events.py      # Event management, search and inventory
│   │   ├── bookings.py    # Booking, history and cancellation
│   │   ├── models.py      # SQLAlchemy models and constraints
│   │   ├── db.py          # Database configuration and sessions
│   │   ├── cli.py         # Secure administrator provisioning
│   │   └── main.py        # FastAPI entry point and CORS
│   ├── migrations/        # Versioned Alembic migrations
│   ├── tests/             # API and PostgreSQL integration tests
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── requirements-browser.txt
├── frontend/
│   ├── src/               # Auth, discovery, bookings, admin and API client
│   ├── package.json
│   └── vite.config.ts
├── docs/
│   ├── REQUIREMENTS.md    # Acceptance matrix
│   ├── TEST_REPORT.md     # Measured verification results
│   ├── CODEX_SUMMARY.md   # Implementation summary (not original transcript)
│   ├── backend-tests.xml  # JUnit results
│   ├── coverage.xml       # Statement coverage
│   └── screenshots/
├── prompts/
│   └── README.md          # AI conversation index
├── .github/workflows/
│   └── verify.yml         # Hosted verification
├── scripts/
│   └── init_env.py        # Generate local secrets
├── compose.yaml           # PostgreSQL services
├── .env.example
└── README.md
```

## Getting started

### Prerequisites

- Git
- Python 3.11 (verified with 3.11.9)
- Node.js 22.12+ (or a compatible newer LTS) and npm
- Docker Engine / Docker Desktop with Docker Compose v2

Run commands from the repository root unless stated otherwise. The examples use PowerShell on Windows.

### 1. Clone and configure

```powershell
git clone https://github.com/JaganParab02/eventora.git
cd eventora
python scripts/init_env.py
docker compose up -d --wait db
```

The initialization script generates distinct local database passwords and a JWT signing secret in the root `.env`. It intentionally refuses to overwrite an existing file. Skip it if a valid local configuration already exists.

| Setting | Purpose |
| --- | --- |
| `DEV_DB_PASSWORD` | Development PostgreSQL credentials |
| `TEST_DB_PASSWORD` | Separate PostgreSQL test credentials |
| `JWT_SECRET` | JWT signing key; generated locally |
| `DEV_DB_PORT` | Optional development port override; defaults to 15433 |
| `FRONTEND_ORIGIN` | Process environment variable; defaults to http://localhost:5173 |
| `VITE_API_BASE_URL` | Frontend API configuration example; http://localhost:8000 |

Never commit generated secrets or use local development credentials for public deployment.

### 2. Start the backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

On macOS or Linux, activate with `source .venv/bin/activate` instead.

| Local service | URL |
| --- | --- |
| REST API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Health endpoint | http://localhost:8000/health |

### 3. Provision an administrator

In a second terminal, from `backend/` with its virtual environment activated:

```powershell
python -m app.cli create-admin --name "Eventora Admin" --email admin@example.com
```

Choose a password of at least 12 characters when prompted. Password entry is hidden. There is no default administrator password; public registration always creates ordinary users.

### 4. Start the frontend

From the repository root, in another terminal:

```powershell
cd frontend
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
npm run dev
```

On macOS or Linux, copy `.env.example` to `.env` only if the latter does not already exist. Open **http://localhost:5173**. Create an account to discover events and view bookings, or sign in with the CLI-provisioned administrator account to manage events. The access token is held in memory; a page refresh requires signing in again.

### Quick manual walkthrough

1. Sign in as the administrator and create a future event with a unique code, a price and available seats.
2. Sign out, register a normal user and sign in.
3. Find the event, select a quantity and book.
4. Open My bookings and check the total, then cancel before the event begins.
5. Return to discovery and verify the restored availability.

## API reference

All event and booking endpoints require `Authorization: Bearer <access_token>`. Only administrators may create, update, delete events or add seats.

| Method | Endpoint | Access |
| --- | --- | --- |
| POST | `/api/auth/register` | Public |
| POST | `/api/auth/login` | Public |
| GET | `/api/events` | Authenticated |
| GET | `/api/events/search` | Authenticated |
| POST | `/api/events` | Admin |
| PUT | `/api/events/{event_id}` | Admin |
| DELETE | `/api/events/{event_id}` | Admin |
| POST | `/api/events/{event_id}/add-seats` | Admin |
| POST | `/api/events/{event_id}/book` | Authenticated |
| GET | `/api/bookings/me` | Authenticated |
| POST | `/api/bookings/{booking_id}/cancel` | Booking owner |

### Try the booking workflow

1. Register using `POST /api/auth/register` with a name, email and password of at least 12 characters.
2. Log in using `POST /api/auth/login` with email and password. Copy the returned `access_token` (30-minute lifetime).
3. Authenticate in Swagger UI using **Authorize**.
4. With an administrator token, create an event using a future, timezone-aware start time:

```json
{
  "event_code": "GOA-TECH-001",
  "name": "Goa Tech Conference",
  "venue": "Panaji, Goa",
  "category": "Conference",
  "starts_at": "2027-06-15T10:00:00+05:30",
  "ticket_price": "499.00",
  "seats_available": 100
}
```

Use a later date if this sample is no longer in the future.

5. As a normal user, list or search upcoming events and use the returned event ID to book:

```json
{
  "tickets": 2
}
```

The booking stores the original price and reduces availability from 100 to 98 seats, assuming no other inventory changes. The total is 998.00. Retrieve the booking with `GET /api/bookings/me`, then cancel it using its booking ID before the event starts.

Search supports `name`, `venue`, `category`, `date_from`, `date_to`, `min_price` and `max_price`. Filters combine using AND; date and price bounds are inclusive, and date-time inputs require timezone information.

Typical errors include `401` for missing/invalid authentication, `403` for prohibited actions, `404` for missing resources, `409` for business conflicts and `422` for invalid request data.

## Testing

Eventora uses the **Red → Green → Refactor** approach: write a behavioral test, observe its failure, implement the required behavior, and improve code where needed while preserving passing tests. The [commit history](https://github.com/JaganParab02/eventora/commits/main/) records 17 explicitly labelled RED commits and 17 GREEN commits at the inspected revision; there are no separately labelled refactor commits.

### Verification at a glance

| Check | Recorded result |
| --- | --- |
| Backend pytest | 45 passed, zero failures or skips |
| Backend statement coverage | 413 / 425 statements (97.18%) |
| Frontend Vitest | 14 passed |
| Real PostgreSQL concurrency and rollback | Passed |
| Browser journeys | Customer and admin, 390px and 1280px widths |
| Lint, typecheck and production build | Passed |
| npm audit | Zero vulnerabilities reported in the documented run |
| GitHub Actions | [Passed for 3caefee](https://github.com/JaganParab02/eventora/actions/runs/49092686284) |

Local counts and coverage are from the committed [verification report](docs/TEST_REPORT.md), [JUnit XML](docs/backend-tests.xml) and [coverage XML](docs/coverage.xml); the hosted workflow result is separate. These numbers describe recorded runs, not a guarantee about future changes.

### Backend

From the repository root:

```powershell
docker compose up -d --wait test-db
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest -q
python -m pytest --cov=app --cov-report=term-missing
```

The test service uses port 5434 and temporary storage. Tests create a fresh PostgreSQL schema, apply migrations, validate the database identity and clean up the test schema afterward. They do not target the development database.

The suite covers authentication, administrator provisioning, event management, search, inventory constraints, booking, cancellation, booking history, database configuration and CORS.

### Frontend

From `frontend/`:

```powershell
npm ci
npm run test -- --run
npm run lint
npm run typecheck
npm run build
```

### Full-stack browser verification

From the repository root, with the backend virtual environment activated and frontend dependencies installed:

```powershell
docker compose up -d --wait test-db
python -m pip install -r backend/requirements-browser.txt
python -m playwright install chromium
python -m pytest -q backend/tests/browser_journeys.py
```

The browser suite starts Vite and FastAPI with an isolated PostgreSQL schema. Leave port 5173 available. The hosted workflow also verifies migrations, schema drift, backend and frontend checks, and browser journeys.

See the [requirements matrix](docs/REQUIREMENTS.md), [verification report](docs/TEST_REPORT.md) and [CI workflow](.github/workflows/verify.yml) for details.

### Stop local services

From the repository root:

```powershell
docker compose down
```

Stop the frontend and backend processes with Ctrl+C. The development database volume remains intact; do not use `docker compose down -v` unless you intend to delete local database data.

## Development roadmap

- [x] Phase 1 — Planning and initialization
- [x] Phase 2 — PostgreSQL database and migrations
- [x] Phase 3 — Backend APIs and business rules
- [x] Phase 4 — Responsive customer and administrator interfaces
- [x] Phase 5 — Verification and documentation
- [x] Public repository and hosted CI verification
- [x] Assessment form submission (owner-reported, 13 December 2026)
- [ ] Original AI conversation evidence — Codex link recorded; ChatGPT histories not yet present in the public index
- [ ] Optional hosted deployment

### Current limitations and future improvements

- Session tokens are stored in memory. Reloading requires authentication again.
- Administrator management lists upcoming events.
- Database settings currently target local Docker Compose services; hosted deployment would require environment-based database configuration, migration changes and secure hosting setup.
- Payments, assigned seating and ticket QR codes are outside the kata scope.

## My AI Usage

AI assistance is explicitly permitted and encouraged in this kata. This project uses AI transparently rather than presenting AI-generated implementation as unaided work.

| Tool | How it has been used |
| --- | --- |
| ChatGPT | Requirements analysis, architecture planning, database and API design discussions, phased Codex instructions and README documentation. |
| OpenAI Codex | Primary implementation assistance: project setup, migrations, API behavior, test writing, debugging and verification as recorded in the Git history. |

### My reflection

I used ChatGPT to understand the assessment requirements, plan the architecture, design the database, and divide the project into structured development phases.

I used Codex as my primary development tool to assist with implementation, test case generation, debugging, refactoring, documentation, and maintaining the Red-Green-Refactor development workflow.

I made decisions regarding the technology stack, project structure, and overall development approach.

This project gave me an opportunity to explore test-driven development, database transactions, concurrency handling, and role-based authentication.

AI helped me accelerate development and identify potential edge cases. However, I recognize that AI-generated code is not always correct and that understanding, reviewing, and testing the implementation remain important responsibilities of a developer.

My biggest takeaway is that AI can improve development productivity, but it cannot replace engineering judgment, problem-solving, and accountability.

### AI attribution and conversation evidence

The original README commit [`4416b02`](https://github.com/JaganParab02/eventora/commit/4416b02a4c2c9b6284b97cbae85b25b389fc8864) lacks an AI co-author trailer. ChatGPT helped draft that README. The original commit is preserved in the history.

Examples of attribution used in AI-assisted commits:

```text
Co-authored-by: Codex <AI@users.noreply.github.com>
Co-authored-by: ChatGPT <AI@users.noreply.github.com>
```

The assessment requires the complete, original conversation history for every relevant AI session. The [AI conversation index](prompts/README.md) currently lists the owner-provided Codex share link; the original ChatGPT planning and README conversations are not yet listed in the inspected public revision. The contents and public accessibility of the Codex link have not been independently verified.

The [Codex implementation summary](docs/CODEX_SUMMARY.md) provides additional context, but does not replace original conversation evidence.

## Author

**[Jagan Parab](https://github.com/JaganParab02)**

Developed as part of the Incubyte Software Craftsperson Apprenticeship assessment.

---

<div align="center">

**Eventora** · Built with a test-first mindset.

</div>
