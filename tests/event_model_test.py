import pytest
from pydantic import ValidationError

from app.models import Event


def valid_event():
    return {
        "event_id": "evt-001",
        "timestamp": "2026-12-08T05:08:24.295944+00:00",
        "device_id": "edge-device-001",
        "subsystem": "CPU",
        "severity": "INFO",
        "metrics": {
            "cpu_usage": 45.7,
            "temperature": 38.6,
            "memory_usage": 72.5
        },
        "raw_message": "CPU usage is normal"
    }


# Test 1: Valid event
def test_valid_event():
    event = Event(**valid_event())

    assert event.event_id == "evt-001"
    assert event.device_id == "edge-device-001"
    assert event.severity == "INFO"
    assert event.metrics["cpu_usage"] == 45.7


# Test 2: Missing required field
def test_missing_field():
    data = valid_event()
    del data["event_id"]

    with pytest.raises(ValidationError):
        Event(**data)


# Test 3: Invalid metrics type
def test_invalid_metrics_type():
    data = valid_event()
    data["metrics"] = "cpu_usage: 45.7"

    with pytest.raises(ValidationError):
        Event(**data)


# Test 4: Invalid metric value
def test_invalid_metric_value():
    data = valid_event()
    data["metrics"] = {
        "cpu_usage": "high"
    }

    with pytest.raises(ValidationError):
        Event(**data)


# Test 5: Invalid field type
def test_invalid_field_type():
    data = valid_event()
    data["event_id"] = 123

    with pytest.raises(ValidationError):
        Event(**data)


# Test 6: Empty metrics
def test_empty_metrics():
    data = valid_event()
    data["metrics"] = {}

    event = Event(**data)

    assert event.metrics == {}


# Test 7: Integer metrics should be accepted
def test_integer_metrics():
    data = valid_event()
    data["metrics"] = {
        "cpu_usage": 45,
        "memory_usage": 70
    }

    event = Event(**data)

    assert event.metrics["cpu_usage"] == 45.0


# Test 8: Extra fields
def test_extra_fields():
    data = valid_event()
    data["unknown_field"] = "unexpected"

    # Pydantic's default behavior is to ignore extra fields.
    event = Event(**data)

    assert not hasattr(event, "unknown_field")


# Test 9: Timestamp
def test_timestamp_format():
    data = valid_event()
    data["timestamp"] = "unexpected"

    with pytest.raises(ValidationError):
        Event(**data)

