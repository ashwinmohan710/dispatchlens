import os
import random
from datetime import datetime, timezone

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("TEST_DATABASE_URL"), reason="needs PostgreSQL")


def test_ingest_quarantine_and_report():
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
    os.environ["SIMULATE"] = "false"
    from fastapi.testclient import TestClient

    from dispatchlens.app import app
    from dispatchlens.generator import make_record

    with TestClient(app) as client:
        record = make_record("booking", datetime.now(timezone.utc), random.Random(5))
        assert client.post("/api/ingest/booking", json=record).json()["passed"]
        record.pop("weight_kg")
        assert not client.post("/api/ingest/booking", json=record).json()["passed"]
        assert client.get("/api/quarantine").json()[0]["issues"][0]["kind"] == "missing_field"
        assert "booking" in client.get("/api/export/quality_by_source.csv").text
        assert client.get("/api/export/records.csv").status_code == 404
        assert client.post("/api/ingest/nope", json={}).status_code == 404
