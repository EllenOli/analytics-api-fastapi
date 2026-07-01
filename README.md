# Student Analytics API

A small, production-shaped **FastAPI** service that exposes analytical data about
students — search, per-student detail, attendance summaries and a **dropout-risk
score**. It ships with a synthetic dataset (generated with [Faker](https://faker.readthedocs.io/)),
so it runs end-to-end with **zero external setup**, and transparently switches to
**PostgreSQL** when the `DB_*` environment variables are present.

> Portfolio project. All data is synthetic — no real people or organizations.

## Architecture

```
                 ┌────────────────────────┐
  HTTP  ─────▶   │  FastAPI (app/main.py)  │
  Bearer token   │  • auth dependency      │
                 │  • CORS middleware      │
                 └───────────┬─────────────┘
                             │  parameterized SQL (SQLAlchemy Core)
                             ▼
                 ┌────────────────────────┐
                 │  Engine (app/db.py)     │
                 │  SQLite  ◀── default    │
                 │  PostgreSQL ◀── DB_*    │
                 └────────────────────────┘
```

Design choices worth noting:

- **Same code, two backends.** `make_engine()` picks PostgreSQL when `DB_HOST`
  is set, otherwise a local SQLite file — the pattern I use to keep local dev
  friction-free while production runs on Postgres.
- **Parameterized SQL everywhere** (`:param` binds) — no string interpolation,
  so the endpoints are safe against SQL injection.
- **Auth as a dependency.** A single `require_auth` dependency guards every route
  and is a no-op when `API_TOKEN` is unset, which keeps the demo one command away.
- **Interactive docs** out of the box at `/docs` (Swagger UI).

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness check |
| GET | `/students/search?q=` | Search students by name |
| GET | `/students/{id}` | Student profile |
| GET | `/students/{id}/attendance` | Attendance summary + absence rate |
| GET | `/risk/score/{id}` | Dropout-risk score for a student |
| GET | `/risk/ranking?limit=` | Students ranked by dropout risk |

## Run it

### Local (SQLite, no Docker)

```bash
pip install -r requirements.txt
python scripts/seed_data.py          # creates analytics.db with synthetic data
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs

### Docker

```bash
docker compose up --build
```

### With authentication

```bash
export API_TOKEN=my-secret-token
uvicorn app.main:app --reload

curl -H "Authorization: Bearer my-secret-token" \
  "http://localhost:8000/risk/ranking?limit=5"
```

## Tech stack

Python 3.12 · FastAPI · SQLAlchemy Core · SQLite / PostgreSQL · Docker · Faker

## Project layout

```
app/
  main.py        # FastAPI app + endpoints
  db.py          # engine factory (SQLite / PostgreSQL) + fetch helper
scripts/
  seed_data.py   # generates synthetic students, attendance, risk scores
Dockerfile
docker-compose.yaml
```
