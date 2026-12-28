"""Endpoints for trying records and contract edits before they reach a live feed."""

import json
import random
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from pydantic import BaseModel, Field

from dispatchlens.compat import compare
from dispatchlens.contracts import Contract, load_contracts
from dispatchlens.generator import break_record, make_record

router = APIRouter(prefix="/api/workbench")
CONTRACTS = load_contracts()


class Draft(BaseModel):
    source: str
    contract: str = Field(max_length=20_000)
    records: str = Field(default="", max_length=100_000)
    as_of: datetime | None = None


def published(source: str) -> Contract:
    if source not in CONTRACTS:
        raise HTTPException(404, "unknown source")
    return CONTRACTS[source]


@router.get("/{source}")
def sample(source: str) -> dict:
    contract = published(source)
    now = datetime.now(timezone.utc)
    rng = random.Random()
    faults = [None, None, "schema_drift", None, "missing_field", "invalid_value", None]
    faults += ["stale_record", None]
    lines = []
    for fault in faults:
        record = make_record(source, now, rng)
        if fault:
            record = break_record(source, record, fault, rng)
        lines.append(json.dumps(record))
    return {"contract": contract.schema, "records": "\n".join(lines), "as_of": now.isoformat()}


def parse_contract(source: str, text: str) -> Contract:
    try:
        schema = json.loads(text)
        if not isinstance(schema, dict):
            raise ValueError("the contract must be a JSON object")
        if "$ref" in text:
            raise ValueError("$ref is not supported in the workbench")
        Draft202012Validator.check_schema(schema)
    except json.JSONDecodeError as exc:
        raise ValueError(f"line {exc.lineno}: {exc.msg}") from exc
    except SchemaError as exc:
        where = ".".join(str(p) for p in exc.path)
        raise ValueError(f"{where}: {exc.message[:160]}") from exc
    old = published(source).schema
    for key in ("title", "x-freshness-seconds", "x-downstream"):
        schema.setdefault(key, old[key])
    return Contract(source, schema)


def check_line(contract: Contract, line: str, as_of: datetime) -> list[dict]:
    try:
        record = json.loads(line)
    except json.JSONDecodeError as exc:
        return [{"kind": "invalid_json", "field": "", "detail": exc.msg}]
    if not isinstance(record, dict):
        return [{"kind": "invalid_json", "field": "", "detail": "expected a JSON object"}]
    return [vars(issue) for issue in contract.check(record, as_of)]


@router.post("/check")
def check(draft: Draft) -> dict:
    published(draft.source)
    as_of = draft.as_of or datetime.now(timezone.utc)
    if as_of.tzinfo is None:
        as_of = as_of.replace(tzinfo=timezone.utc)
    try:
        contract = parse_contract(draft.source, draft.contract)
        lines = [
            {"line": number, "issues": check_line(contract, line, as_of)}
            for number, line in enumerate(draft.records.split("\n"), 1)
            if line.strip()
        ][:500]
        changes = compare(published(draft.source).schema, contract.schema)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        return {"error": str(exc)[:240], "lines": [], "changes": []}
    return {"error": None, "lines": lines, "changes": changes}
