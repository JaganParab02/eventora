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

[Features](#features) · [Architecture](#architecture) · [Getting started](#getting-started) · [API reference](#api-reference) · [Testing](#testing) · [My AI Usage](#my-ai-usage)

</div>

---

## Overview

Eventora is an event ticket booking application developed for the **Incubyte Software Craftsperson Apprenticeship — Event Ticket Booking System TDD Kata**.

The project addresses a deceptively simple problem: how to let multiple people reserve limited inventory without overselling tickets, preserve the original booking price when an event is updated, and restore seats exactly once when a reservation is cancelled.

A REST API backed by PostgreSQL supports the React and TypeScript frontend. Development is organized around small, test-first changes and explicit business rules.

> **Development status:** Phases 1–3 (initialization, database and backend) are implemented. The React application currently contains an initial scaffold; functional customer and administrator interfaces, final test report, screenshots and deployment are pending. Documentation reflects the repository inspected at commit `8f55036`.

## Features

| Capability | Status |
| --- | --- |
| User registration and login | Backend implemented |
| Expiring JWT bearer tokens and administrator authorization | Backend implemented |
| Event creation, editing and soft deletion | Backend implemented |
| Upcoming event listing and combined search filters | Backend implemented |
| Ticket booking with transactional inventory changes | Backend implemented |
| Booking price snapshots and private booking history | Backend implemented |
| Owner-only cancellation and one-time seat restoration | Backend implemented |
| Administrator seat additions | Backend implemented |
| Responsive event discovery, booking and admin interfaces | Planned — Phase 4 |
| Final end-to-end verification and deployment | Planned — Phase 5 |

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

The backend uses focused route modules, Pydantic validation, SQLAlchemy models and a shared database session dependency. PostgreSQL is the authoritative source of inventory and bookings. The frontend in this diagram represents the target architecture; functional screens are not yet implemented.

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

For example, if an event has five seats and two users concurrently request four and three seats, only one of those requests can succeed. The remaining inventory is checked while the event row is locked.

### Technology stack

| Layer | Tools |
| --- | --- |
| API | Python, FastAPI, Pydantic, Uvicorn |
| Persistence | PostgreSQL 17, SQLAlchemy 2, psycopg, Alembic |
| Security | Argon2, PyJWT (HS256), role and ownership checks |
| Web | React 19, TypeScript, Vite, Tailwind CSS |
| Testing | pytest, HTTPX, pytest-cov, Vitest, React Testing Library |
| Local infrastructure | Docker Compose, isolated development and test databases |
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
│   └── requirements-dev.txt
├── frontend/
│   ├── src/               # React application scaffold
│   ├── package.json
│   └── vite.config.ts
├── scripts/
│   └── init_env.py        # Generate local secrets
├── compose.yaml           # PostgreSQL services
├── .env.example
└── README.md
```

## Getting started

### Prerequisites

- Git
- Python 3.12 or newer recommended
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

On macOS or Linux, copy `.env.example` to `.env` only if the latter does not already exist. Open **http://localhost:5173**. The current UI is a scaffold; use Swagger UI to exercise the backend until the functional frontend is ready.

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

Eventora follows **Red → Green → Refactor**: specify behavior with a failing test, implement the smallest correct change, then improve the code while keeping the tests green. The [commit history](https://github.com/JaganParab02/eventora/commits/main/) records test-first development in separate commits.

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

### Test report

Backend and frontend test files are present. Earlier GREEN commit descriptions report focused and regression verification by Codex. A fresh full-suite run, measured pass counts and coverage are still required before submission; this README does not claim unverified results.

## Development roadmap

- [x] Phase 1 — Initialize the project and testing environment
- [x] Phase 2 — Persistent PostgreSQL database and migrations
- [x] Phase 3 — Backend API and business rules
- [ ] Phase 4 — Responsive user and administrator interfaces
- [ ] Phase 5 — Final testing, documentation and optional deployment

### Screenshots and live demo

Final application screenshots and a deployed link will be added after the functional frontend is implemented and verified.

### Current limitations

The browser application is not yet feature-complete. Database connection settings currently target local Compose services, so hosted deployment requires configuration changes and verification. Final production hardening, CI and end-to-end results are not yet documented.

## My AI Usage

AI assistance is explicitly permitted and encouraged in this kata. This project uses AI transparently rather than presenting AI-generated implementation as unaided work.

| Tool | How it has been used |
| --- | --- |
| ChatGPT | Requirements analysis, architecture planning, database and API design discussions, phased Codex instructions and README documentation. |
| OpenAI Codex | Primary implementation assistance: project setup, migrations, API behavior, test writing, debugging and verification as recorded in the Git history. |

The development approach is to use AI to accelerate repetitive implementation and expose edge cases, while keeping requirements, security decisions, transaction behavior and verification visible for review. AI-generated suggestions are not evidence of correctness by themselves; actual test execution and review remain essential. The project owner should add a personal reflection on the final development experience before submission.

AI-assisted commits include co-author trailers, for example:

```text
Co-authored-by: Codex <AI@users.noreply.github.com>
```

The assessment also requires the complete, original AI conversation history for every assessment-related session in a root `prompts/` directory or as public share links. These histories have not yet been published in the repository. Preserve the original exported format and redact only permitted sensitive details before submission.

## Author

**[Jagan Parab](https://github.com/JaganParab02)**

Developed as part of the Incubyte Software Craftsperson Apprenticeship assessment.

---

<div align="center">

**Eventora** · Built with a test-first mindset.

</div>
