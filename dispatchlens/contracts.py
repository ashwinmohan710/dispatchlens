"""Checks one record against its contract. Pure functions, no I/O."""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from pydantic import ValidationError

from dispatchlens.models import MODELS

CONTRACT_DIR = Path(__file__).resolve().parents[1] / "contracts"


@dataclass(frozen=True)
class Issue:
    kind: str  # schema_drift | missing_field | invalid_value | stale_record
    field: str
    detail: str


@dataclass(frozen=True)
class Contract:
    name: str
    schema: dict

    @property
    def title(self) -> str:
        return self.schema["title"]

    @property
    def freshness_seconds(self) -> int:
        return self.schema["x-freshness-seconds"]

    @property
    def downstream(self) -> list[str]:
        return self.schema["x-downstream"]

    def check(self, record: dict, received_at: datetime) -> list[Issue]:
        issues: list[Issue] = []
        validator = Draft202012Validator(self.schema, format_checker=FormatChecker())
        for error in validator.iter_errors(record):
            path = ".".join(str(p) for p in error.path)
            if error.validator == "required":
                missing = error.message.split("'")[1]
                issues.append(Issue("missing_field", missing, "required field is absent"))
            elif error.validator == "additionalProperties":
                for name in sorted(set(record) - set(self.schema.get("properties", {}))):
                    issues.append(Issue("schema_drift", name, "field is not in the contract"))
            elif error.validator == "type":
                actual = type(error.instance).__name__
                detail = f"expected {error.validator_value}, received {actual}"
                issues.append(Issue("schema_drift", path, detail))
            else:
                issues.append(Issue("invalid_value", path, error.message[:200]))

        if not issues:
            try:
                MODELS[self.name].model_validate(record)
            except ValidationError as exc:
                for error in exc.errors():
                    if error["type"] == "missing":
                        continue  # presence is the schema's job
                    field = ".".join(str(p) for p in error["loc"]) or "record"
                    detail = error["msg"].removeprefix("Value error, ")
                    issues.append(Issue("invalid_value", field, detail))

        age = _age_seconds(record.get("event_time"), received_at)
        if age is not None and age > self.freshness_seconds:
            detail = f"{age:.0f}s old, limit is {self.freshness_seconds}s"
            issues.append(Issue("stale_record", "event_time", detail))
        return sorted(issues, key=lambda issue: issue.kind != "schema_drift")


def _age_seconds(value: object, now: datetime) -> float | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return (now - parsed).total_seconds()
    except (ValueError, TypeError):
        return None


def load_contracts(directory: Path = CONTRACT_DIR) -> dict[str, Contract]:
    contracts = {}
    for path in sorted(directory.glob("*.schema.json")):
        name = path.name.removesuffix(".schema.json")
        schema = json.loads(path.read_text())
        Draft202012Validator.check_schema(schema)
        contracts[name] = Contract(name, schema)
    return contracts
