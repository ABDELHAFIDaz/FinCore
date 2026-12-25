# Digital Banking Management System (DBMS)

REST API for FinBank Solutions: centralized management of clients, managers,
accounts and transactions, with consistent balances and a full history.

**Stack:** Python 3.12, FastAPI, Pydantic 2, SQLAlchemy 2, PostgreSQL, Alembic, uv.

## Architecture

Modular monolith, one folder per feature, lightweight layering:

```
Router -> Service (abstract contract + implementation) -> Repository -> Database
```

```
src/app/
  core/           config, database, logging, exceptions, handlers, pagination, security
  auth/           login and token refresh (no table of its own)
  users/          users and roles
  assignments/    client <-> manager assignments
  accounts/       checking / savings accounts and limit rules
  transactions/   deposits, withdrawals, transfers, history
```

Each module contains `models.py`, `schemas.py`, `mapper.py`, `repository.py`,
`service.py` (abstract contract), `service_impl.py`, `exceptions.py`,
`dependencies.py` and `router.py`. Modules communicate through services only,
never through repositories.

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- PostgreSQL 16 (or Docker)

## Installation

```bash
git clone <repository-url>
cd FinCore
uv sync
```

## Configuration

```bash
cp .env.example .env
```

Edit `.env` if needed:

```env
APP_NAME=DBMS
APP_ENV=development
DEBUG=true
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/dbms
LOG_LEVEL=INFO

# JWT (generate a key: python -c "import secrets; print(secrets.token_hex(32))")
JWT_SECRET_KEY=change-me-with-a-random-key-of-at-least-32-characters
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# Password given to admin@finbank.com by the migration
ADMIN_PASSWORD=change-me-now
```

### Database with Docker

```bash
docker run --name dbms-db -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=dbms \
  -p 127.0.0.1:5432:5432 -d postgres:16
```

The password in `DATABASE_URL` (`.env`) must match `POSTGRES_PASSWORD` used here.

## Database migrations (Alembic)

```bash
uv run alembic upgrade head                              # apply all migrations
uv run alembic current                                   # show current revision
uv run alembic history                                   # list revisions
uv run alembic revision --autogenerate -m "message"      # create a migration
uv run alembic downgrade -1                              # undo the last migration
```

The migrations create the tables, seed the three roles and create a default
administrator (`admin@finbank.com`, id `1`).

## Run

```bash
uv run uvicorn app.main:app --reload
```

- Swagger UI: http://localhost:8000/docs
- Health check: http://localhost:8000/health

## Authentication

The API uses stateless JWT authentication. Passwords are hashed with bcrypt.

1. `POST /auth/login` with `email` and `password` returns an access token and a refresh token.
2. In Swagger, click **Authorize** and paste the access token.
3. When it expires, send the refresh token to `POST /auth/refresh`.

The first account is `admin@finbank.com`, with the `ADMIN_PASSWORD` set in `.env`
when the migrations run. The admin sets a password when creating each user.
Blocked users cannot log in, call protected routes or refresh their token.

## Banking assistant

`POST /assistant/ask` (any logged-in user) sends a banking question to the Gemini API.
Create a key in Google AI Studio and put it in `.env`:

```env
# Banking assistant (LLM)
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.1-flash-lite
LLM_TEMPERATURE=0.3
LLM_TOP_P=0.9
LLM_MAX_OUTPUT_TOKENS=1024
LLM_TIMEOUT_SECONDS=30
```

## Run with Docker

Create `.env` from `.env.example` (set `JWT_SECRET_KEY` and `ADMIN_PASSWORD`), then:

```bash
docker compose up --build
```

This starts PostgreSQL, waits until it is healthy, applies the migrations and serves
the API on http://localhost:8000/docs. The data is kept in the `postgres_data` volume.

```bash
docker compose down      # stop, keep the data
docker compose down -v   # stop and delete the data
```

## Tests

```bash
uv run pytest
```

Unit tests (mocks) are in `tests/unit`, integration tests (`TestClient`, SQLite in
memory) in `tests/integration`. PostgreSQL is not needed. The command also prints
the coverage and writes the HTML report to `htmlcov/index.html`.

## Main endpoints

| Area | Endpoints | Who |
|---|---|---|
| Users | `POST/GET /users`, `GET/PATCH /users/{id}`, `POST /users/{id}/block\|unblock`, `GET /users/me` | Admin (`/me`: anyone) |
| Assignments | `PUT /assignments/{client_id}`, `GET /assignments`, `GET /assignments/{client_id}` | Admin |
| My clients | `GET /managers/me/clients`, `GET/PATCH /managers/me/clients/{id}` | Manager |
| Accounts | `POST /accounts`, `POST /accounts/{id}/block\|unblock` | Manager |
| Accounts | `GET /accounts`, `GET /accounts/{id}` | Client (own), Manager (assigned), Admin (all) |
| Transactions | `POST /transactions/deposits\|withdrawals\|transfers` | Client |
| Transactions | `GET /transactions`, `GET /transactions/{id}` | Client, Manager, Admin (scoped) |

All list endpoints share one pagination format (`page`, `size` in the query;
`items`, `total`, `page`, `size`, `pages` in the response) and support search,
filters and sorting.

## Business rules

- Checking account: withdrawal max 2,000 MAD per operation, 5,000 MAD per day.
- Savings account: withdrawal max 500 MAD per operation, 1,000 MAD per day.
- Only withdrawals count toward the daily limit. The "day" is the UTC day.
- No overdraft. Amounts are strictly positive. `Decimal` is used for all money.
- A client has at most one checking and one savings account.
- A client has exactly one manager (reassignment replaces it).
- Transfers are allowed only between two active, distinct accounts of the same client.
- Blocked users and blocked accounts cannot operate. History is preserved.
- Transactions cannot be modified or deleted.
- Financial operations are atomic: account rows are locked (`SELECT ... FOR UPDATE`),
  there is a single commit on success and a full rollback on any failure.

## Error format

All errors share the same shape:

```json
{
  "error": {
    "code": "INSUFFICIENT_FUNDS",
    "message": "Insufficient balance for this operation."
  }
}
```

Validation errors (`VALIDATION_ERROR`, HTTP 422) also include a `details` list with
the faulty fields. Technical errors are logged server-side and return a generic
message without internal details.

## Class diagram

![Class diagram](docs/class_diagram.png)