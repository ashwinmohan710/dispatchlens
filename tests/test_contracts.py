import random
from datetime import datetime, timezone

import pytest

from dispatchlens.contracts import load_contracts
from dispatchlens.generator import break_record, make_record

CONTRACTS = load_contracts()
NOW = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)


@pytest.mark.parametrize("source", CONTRACTS)
def test_generated_records_pass(source):
    rng = random.Random(1)
    for _ in range(200):
        assert CONTRACTS[source].check(make_record(source, NOW, rng), NOW) == []


@pytest.mark.parametrize("source", CONTRACTS)
@pytest.mark.parametrize(
    "fault", ["schema_drift", "missing_field", "stale_record", "invalid_value"]
)
def test_each_fault_is_detected(source, fault):
    rng = random.Random(2)
    for _ in range(25):
        record = break_record(source, make_record(source, NOW, rng), fault, rng)
        kinds = {i.kind for i in CONTRACTS[source].check(record, NOW)}
        assert fault in kinds


def test_type_change_is_drift():
    record = make_record("booking", NOW, random.Random(3)) | {"pieces": "4"}
    issues = CONTRACTS["booking"].check(record, NOW)
    assert [(i.kind, i.field) for i in issues] == [("schema_drift", "pieces")]


def test_garbage_timestamp_does_not_crash():
    record = make_record("booking", NOW, random.Random(4)) | {"event_time": "yesterday"}
    assert CONTRACTS["booking"].check(record, NOW)
