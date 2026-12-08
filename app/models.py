from pydantic import BaseModel, ValidationError

class Event(BaseModel):
    event_id: str
    timestamp: str
    device_id: str
    subsystem: str
    severity: str
    metrics: dict[str, float]
    raw_message: str

