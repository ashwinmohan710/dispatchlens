"""DispatchLens API: ingests cargo events, checks contracts and serves the dashboard."""

import asyncio
import csv
import io
import logging
import os
import random
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from dispatchlens.contracts import load_contracts
from dispatchlens.generator import FAULTS, break_record, make_record
from dispatchlens.store import Store
from dispatchlens.workbench import router as workbench

log = logging.getLogger("dispatchlens")
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://lens:lens@localhost:5432/lens")
SIMULATE = os.environ.get("SIMULATE", "true").lower() == "true"
STATIC_DIR = os.environ.get("STATIC_DIR", "dashboard/dist")
CONTRACTS = load_contracts()


def ingest(app: FastAPI, source: str, record: dict) -> dict:
    received = datetime.now(timezone.utc)
    issues = CONTRACTS[source].check(record, received)
    record_id = app.state.store.save(source, record, issues, received)
    return {"id": record_id, "passed": not issues, "issues": [i.__dict__ for i in issues]}


async def simulate(app: FastAPI) -> None:
    rng = random.Random()
    cycle = 0
    while True:
        try:
            now = datetime.now(timezone.utc)
            for source in CONTRACTS:
                fault, until = app.state.faults.get(source, (None, 0.0))
                if time.monotonic() > until:
                    app.state.faults.pop(source, None)
                    fault = None
                if fault == "silent_feed":
                    continue
                record = make_record(source, now, rng)
                if fault and rng.random() < 0.7:
                    record = break_record(source, record, fault, rng)
                await asyncio.to_thread(ingest, app, source, record)
            cycle += 1
            if cycle % 300 == 0:
                await asyncio.to_thread(app.state.store.prune)
        except Exception:
            log.exception("Simulator cycle failed")
        await asyncio.sleep(0.5)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.store = Store(DATABASE_URL)
    app.state.faults = {}
    task = asyncio.create_task(simulate(app)) if SIMULATE else None
    yield
    if task:
        task.cancel()
    app.state.store.close()


app = FastAPI(title="DispatchLens", version="1.0.0", lifespan=lifespan)


class Fault(BaseModel):
    source: str
    kind: str
    seconds: int = Field(default=20, ge=5, le=120)


def known(source: str) -> str:
    if source not in CONTRACTS:
        raise HTTPException(404, "unknown source")
    return source


app.include_router(workbench)


@app.get("/health")
def health() -> dict[str, str]:
    app.state.store.query("SELECT 1")
    return {"status": "ok"}


@app.post("/api/ingest/{source}", status_code=201)
def post_record(source: str, record: dict) -> dict:
    return ingest(app, known(source), record)


@app.get("/api/overview")
def overview() -> dict:
    store = app.state.store
    stats = {r["source"]: r for r in store.query("SELECT * FROM quality_by_source")}
    recent = {
        r["source"]: r
        for r in store.query(
            "SELECT source, count(*) AS records, count(*) FILTER (WHERE passed) AS passed "
            "FROM records WHERE received_at > now() - interval '30 seconds' GROUP BY source"
        )
    }
    now = datetime.now(timezone.utc)
    sources = []
    for name, contract in CONTRACTS.items():
        total = stats.get(name)
        window = recent.get(name)
        age = (now - total["last_received"]).total_seconds() if total else None
        rate = round(100 * window["passed"] / window["records"], 1) if window else None
        if age is None:
            status = "waiting"
        elif age > contract.freshness_seconds:
            status = "stale"
        elif rate is not None and rate < 95:
            status = "failing"
        else:
            status = "healthy"
        fault = app.state.faults.get(name)
        sources.append(
            {
                "name": name,
                "title": contract.title,
                "status": status,
                "records": total["records"] if total else 0,
                "pass_rate": float(total["pass_rate"]) if total else None,
                "recent_pass_rate": rate,
                "age_seconds": round(age, 1) if age is not None else None,
                "freshness_seconds": contract.freshness_seconds,
                "downstream": contract.downstream,
                "fault": fault[0] if fault and fault[1] > time.monotonic() else None,
            }
        )
    trend = store.query(
        "SELECT source, to_timestamp(floor(extract(epoch FROM received_at) / 5) * 5) AS bucket, "
        "round(100.0 * count(*) FILTER (WHERE passed) / count(*), 1)::float AS pass_rate "
        "FROM records WHERE received_at > now() - interval '3 minutes' GROUP BY 1, 2 ORDER BY 2"
    )
    summary = store.query("SELECT * FROM issue_summary ORDER BY last_seen DESC LIMIT 12")
    return {"sources": sources, "trend": trend, "issues": summary, "simulating": SIMULATE}


@app.get("/api/quarantine")
def quarantine(source: str = "", limit: int = Query(default=12, ge=1, le=100)) -> list[dict]:
    return app.state.store.query(
        "SELECT r.id, r.source, r.received_at, r.payload, "
        "json_agg(json_build_object('kind', i.kind, 'field', i.field, 'detail', i.detail)) "
        "AS issues FROM records r JOIN issues i ON i.record_id = r.id "
        "WHERE NOT r.passed AND (%s = '' OR r.source = %s) "
        "GROUP BY r.id ORDER BY r.id DESC LIMIT %s",
        (source, source, limit),
    )


@app.get("/api/contracts/{source}")
def contract(source: str) -> dict:
    return CONTRACTS[known(source)].schema


@app.post("/api/faults", status_code=202)
def inject(fault: Fault) -> dict[str, str]:
    if not SIMULATE:
        raise HTTPException(403, "simulator is disabled")
    if fault.kind not in FAULTS:
        raise HTTPException(422, "unknown fault")
    app.state.faults[known(fault.source)] = (fault.kind, time.monotonic() + fault.seconds)
    return {"status": "injected"}


@app.get("/api/export/{view}.csv")
def export(view: str) -> Response:
    if view not in {"quality_by_source", "quality_by_minute", "issue_summary"}:
        raise HTTPException(404, "unknown report")
    rows = app.state.store.query(f"SELECT * FROM {view}")
    buffer = io.StringIO()
    if rows:
        writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return Response(buffer.getvalue(), media_type="text/csv")


if Path(STATIC_DIR).is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="dashboard")
