"""Pydantic models enforce the cross-field business rules a JSON Schema cannot express."""

from pydantic import AwareDatetime, BaseModel, ConfigDict, model_validator


class Event(BaseModel):
    model_config = ConfigDict(extra="ignore")

    event_id: str
    event_time: AwareDatetime


class Booking(Event):
    origin: str
    destination: str
    pieces: int
    weight_kg: float

    @model_validator(mode="after")
    def check(self):
        if self.origin == self.destination:
            raise ValueError("origin and destination must differ")
        if self.weight_kg / self.pieces > 5000:
            raise ValueError("average piece weight above 5,000 kg")
        return self


class WarehouseScan(Event):
    station: str
    milestone: str


class FlightManifest(Event):
    payload_kg: float
    capacity_kg: float

    @model_validator(mode="after")
    def check(self):
        if self.payload_kg > self.capacity_kg:
            raise ValueError("payload exceeds aircraft capacity")
        return self


MODELS: dict[str, type[Event]] = {
    "booking": Booking,
    "warehouse_scan": WarehouseScan,
    "flight_manifest": FlightManifest,
}
