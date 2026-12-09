import pytest
import json
from pydantic import ValidationError

from app.models import DiagnosticsResult


def valid_result():
    return {
        "root_cause_hypothesis": "High CPU usage caused by excessive background processing.",
        "cited_event_ids": ["evt-001", "evt-002"],
        "recommended_actions": [
            "Investigate background processes",
            "Optimize CPU usage",
        ],
        "security_alerts": ["Unusual CPU activity detected"],
    }


# Test 1: Valid result
def test_valid_result():
    result = DiagnosticsResult(**valid_result())

    assert result.root_cause_hypothesis == (
        "High CPU usage caused by excessive background processing."
    )
    assert result.cited_event_ids == ["evt-001", "evt-002"]
    assert len(result.recommended_actions) == 2
    assert len(result.security_alerts) == 1


# Test 2: Missing required field
def test_missing_field():
    data = valid_result()
    del data["root_cause_hypothesis"]

    with pytest.raises(ValidationError):
        DiagnosticsResult(**data)


# Test 3: Invalid root_cause_hypothesis type
def test_invalid_hypothesis_type():
    data = valid_result()
    data["root_cause_hypothesis"] = 123

    with pytest.raises(ValidationError):
        DiagnosticsResult(**data)


# Test 4: Invalid cited_event_ids type
def test_invalid_cited_event_ids():
    data = valid_result()
    data["cited_event_ids"] = "evt-001"

    with pytest.raises(ValidationError):
        DiagnosticsResult(**data)


# Test 5: Invalid item type in cited_event_ids
def test_invalid_event_id_type():
    data = valid_result()
    data["cited_event_ids"] = ["evt-001", 123]

    with pytest.raises(ValidationError):
        DiagnosticsResult(**data)


# Test 6: Empty lists
def test_empty_lists():
    data = valid_result()
    data["cited_event_ids"] = []
    data["recommended_actions"] = []
    data["security_alerts"] = []

    result = DiagnosticsResult(**data)

    assert result.cited_event_ids == []
    assert result.recommended_actions == []
    assert result.security_alerts == []


# Test 7: Invalid recommended_actions type
def test_invalid_recommended_actions():
    data = valid_result()
    data["recommended_actions"] = "Optimize CPU usage"

    with pytest.raises(ValidationError):
        DiagnosticsResult(**data)


# Test 8: Invalid security_alerts type
def test_invalid_security_alerts():
    data = valid_result()
    data["security_alerts"] = "Unusual activity"

    with pytest.raises(ValidationError):
        DiagnosticsResult(**data)


# Test 9: Extra fields
def test_extra_fields():
    data = valid_result()
    data["unknown_field"] = "unexpected"

    result = DiagnosticsResult(**data)

    assert not hasattr(result, "unknown_field")


# Test 10: Valid JSON parsing
def test_validate_result():
    data = json.dumps(valid_result())

    result, error = DiagnosticsResult.validate_result(data)

    assert error is None
    assert isinstance(result, DiagnosticsResult)


# Test 11: Invalid JSON
def test_invalid_json():
    data = '{"root_cause_hypothesis": invalid}'

    result, error = DiagnosticsResult.validate_result(data)

    assert result is None
    assert error is not None


# Test 12: JSON with missing required field
def test_validate_result_missing_field():
    data = valid_result()
    del data["root_cause_hypothesis"]

    result, error = DiagnosticsResult.validate_result(json.dumps(data))

    assert result is None
    assert error is not None


# Test 13: JSON with invalid field type
def test_validate_result_invalid_type():
    data = valid_result()
    data["root_cause_hypothesis"] = 123

    result, error = DiagnosticsResult.validate_result(json.dumps(data))

    assert result is None
    assert error is not None


# Test 14: Valid JSON with empty lists
def test_validate_result_empty_lists():
    data = {
        "root_cause_hypothesis": "No significant issue detected.",
        "cited_event_ids": [],
        "recommended_actions": [],
        "security_alerts": [],
    }

    result, error = DiagnosticsResult.validate_result(json.dumps(data))

    assert error is None
    assert result is not None
    assert result.cited_event_ids == []


# Test 15: JSON with only required field
def test_validate_result_only_required_field():
    data = {"root_cause_hypothesis": "CPU usage is normal."}

    result, error = DiagnosticsResult.validate_result(json.dumps(data))

    assert error is None
    assert result is not None
    assert result.cited_event_ids == []
    assert result.recommended_actions == []
    assert result.security_alerts == []


# Test 16: JSON with null required field
def test_validate_result_null_hypothesis():
    data = valid_result()
    data["root_cause_hypothesis"] = None

    result, error = DiagnosticsResult.validate_result(json.dumps(data))

    assert result is None
    assert error is not None
    assert "root_cause_hypothesis" in error
