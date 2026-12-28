import json

from fastapi.testclient import TestClient

from dispatchlens.app import app
from dispatchlens.compat import compare, main
from dispatchlens.contracts import CONTRACT_DIR

client = TestClient(app)
BOOKING = json.loads((CONTRACT_DIR / "booking.schema.json").read_text())


def check(contract: str, records: str, as_of: str | None = None) -> dict:
    body = {"source": "booking", "contract": contract, "records": records, "as_of": as_of}
    return client.post("/api/workbench/check", json=body).json()


def test_sample_reports_errors_by_line():
    sample = client.get("/api/workbench/booking").json()
    result = check(json.dumps(sample["contract"]), sample["records"], sample["as_of"])
    failing = [line["line"] for line in result["lines"] if line["issues"]]
    assert failing == [3, 5, 6, 8]
    assert result["changes"] == []


def test_bad_input_is_reported_not_raised():
    assert check("{", "")["error"]
    assert check('{"type": 5}', "")["error"]
    result = check(json.dumps(BOOKING), "not json\n\n[1]")
    assert [line["line"] for line in result["lines"]] == [1, 3]
    assert check('{"properties": []}', "{}")["error"]


def test_breaking_and_safe_changes(tmp_path):
    edited = json.loads(json.dumps(BOOKING))
    edited["properties"]["priority"] = {"type": "string"}
    assert [c["breaking"] for c in compare(BOOKING, edited)] == [False]
    del edited["properties"]["weight_kg"]
    assert any(c["breaking"] and c["field"] == "weight_kg" for c in compare(BOOKING, edited))
    old, new = tmp_path / "old.json", tmp_path / "new.json"
    old.write_text(json.dumps(BOOKING))
    new.write_text(json.dumps(edited))
    assert main([str(old), str(new)]) == 1
    assert main([str(old), str(old)]) == 0
