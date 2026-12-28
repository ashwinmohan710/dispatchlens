# DispatchLens

A data contract monitor for air cargo event streams. Booking, warehouse scan and flight manifest
events are checked as they arrive. Records that break their contract are quarantined before they
reach downstream reports.

![Monitor view while the booking feed is drifting](docs/dashboard.png)

## What it checks

| Problem | How it is found |
| --- | --- |
| Schema drift | Undeclared fields and type changes against versioned JSON Schemas |
| Missing fields | Required fields in each JSON Schema |
| Invalid values | Schema constraints, then Pydantic cross-field rules |
| Stale records | Event age against a freshness limit set per feed |
| Silent feeds | No records within the freshness limit |

## Stack

Python, FastAPI, Pydantic, JSON Schema, PostgreSQL, SQL quality views, Power BI, React,
TypeScript, Docker, GitHub Actions.

## Run it

With Docker:

```bash
docker compose up --build
```

Without Docker (Python 3.10+, Node 20+):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
(cd dashboard && npm ci && npm run build)
python scripts/run_local.py
```

Open http://localhost:8000 with Docker, or http://localhost:8091 without it. The feeds are
simulated. Use "Break feed" to send drifting, incomplete, stale or invalid records.

## Reporting

SQL views in `sql/schema.sql` drive both the dashboard and Power BI. See `powerbi/` for the
queries, measures and report steps.

## Test

```bash
pytest
TEST_DATABASE_URL=postgresql://lens:lens@localhost:5432/lens pytest
```
