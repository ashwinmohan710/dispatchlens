"""Synthetic air cargo feeds, with switchable faults that mimic real upstream breakages."""

import random
import uuid
from datetime import datetime, timedelta

STATIONS = ["DFW", "ORD", "MEM", "ANC", "FRA", "HKG", "LAX", "MIA"]
FAULTS = ("schema_drift", "missing_field", "stale_record", "invalid_value", "silent_feed")


def make_record(source: str, now: datetime, rng: random.Random) -> dict:
    origin, destination = rng.sample(STATIONS, 2)
    base = {
        "event_id": str(uuid.UUID(int=rng.getrandbits(128))),
        "event_time": (now - timedelta(seconds=rng.uniform(0, 3))).isoformat(),
    }
    awb = f"{rng.randint(1, 999):03d}-{rng.randint(0, 99999999):08d}"
    pieces = rng.randint(1, 40)
    if source == "booking":
        weight = round(pieces * rng.uniform(12, 220), 1)
        route = {"origin": origin, "destination": destination}
        return base | {"awb": awb, **route, "pieces": pieces, "weight_kg": weight}
    if source == "warehouse_scan":
        milestone = rng.choice(["received", "screened", "built_up", "loaded"])
        return base | {"awb": awb, "station": origin, "milestone": milestone, "pieces": pieces}
    capacity = rng.choice([23000, 52000, 102000])
    return base | {
        "flight": f"{rng.choice(['AA', 'UA', 'FX', 'CV'])}{rng.randint(100, 9999)}",
        "origin": origin,
        "destination": destination,
        "awb_count": rng.randint(5, 180),
        "payload_kg": round(capacity * rng.uniform(0.35, 0.96)),
        "capacity_kg": capacity,
    }


def break_record(source: str, record: dict, fault: str, rng: random.Random) -> dict:
    broken = dict(record)
    target = {"booking": "weight_kg", "warehouse_scan": "station", "flight_manifest": "payload_kg"}
    field = target[source]
    if fault == "schema_drift":
        renamed = {"weight_kg": "weight_lb", "station": "station_code", "payload_kg": "payload"}
        value = broken.pop(field)
        broken[renamed[field]] = round(value * 2.2046, 1) if field == "weight_kg" else value
    elif fault == "missing_field":
        broken.pop(rng.choice(["event_id", field]))
    elif fault == "stale_record":
        old = datetime.fromisoformat(broken["event_time"]) - timedelta(minutes=rng.randint(5, 90))
        broken["event_time"] = old.isoformat()
    elif fault == "invalid_value":
        if source == "booking":
            broken["destination"] = broken["origin"]
        elif source == "warehouse_scan":
            broken["milestone"] = "misplaced"
        else:
            broken["payload_kg"] = broken["capacity_kg"] + rng.randint(500, 9000)
    return broken
