import json
from datetime import datetime
from pydantic import BaseModel, ValidationError


class Event(BaseModel):
    event_id: str
    timestamp: datetime
    device_id: str
    subsystem: str
    severity: str
    metrics: dict[str, float]
    raw_message: str

    @classmethod
    def validate_event(cls, data):
        try:
            return cls(**json.loads(data)), None

        except ValidationError as e:
            errors = []
            for error in e.errors():
                field = ".".join(str(x) for x in error["loc"])
                reason = error["msg"]
                errors.append(f"{field} - {reason}")
            return None, f"{", ".join(errors)}"

        except Exception as e:
            return None, f"{e}"


class DiagnosticsResult(BaseModel):
    root_cause_hypothesis: str
    cited_event_ids: list[str] = []
    recommended_actions: list = []
    security_alerts: list = []

    @classmethod
    def validate_result(cls, data):
        try:
            return cls(**json.loads(data)), None

        except ValidationError as e:
            errors = []
            for error in e.errors():
                field = ".".join(str(x) for x in error["loc"])
                reason = error["msg"]
                errors.append(f"{field} - {reason}")
            return None, f"{", ".join(errors)}"

        except Exception as e:
            return None, f"{e}"
