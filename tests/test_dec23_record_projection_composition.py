import pytest
from pyweb import record_projection as p


def test_projection_contracts():
    row = {"id": 1, "secret": "key", "nested": [1], "null": None}
    assert p.project_records([row], ["id"]) == ({"id": 1},)
    assert p.exclude_record(row, ["id"]) == {"secret": "key", "nested": [1], "null": None}
    assert p.rename_record({"a": 1, "b": 2}, {"a": "b", "b": "a"}) == {"b": 1, "a": 2}
    assert p.missing_record_fields(row, ["null", "missing"]) == ("missing",)
    assert p.unexpected_record_fields({"x": 1, "y": 2}, ["x"]) == ("y",)
    assert p.require_record_shape({"id": 1}, required=["id"], allowed=["id", "name"]) == {"id": 1}
    assert p.redact_record(row, ["secret"])["secret"] == "[REDACTED]"
    detached = p.project_detached(row, ["nested"])
    detached["nested"].append(2)
    assert row["nested"] == [1]
    assert p.project_defaults(row, {"null": 7, "missing": 8}) == {"null": None, "missing": 8}
    assert p.record_changes({"a": None, "b": False}, {"b": 0}, ["a", "b"]) == {
        "a": {"before_present": True, "after_present": False, "before": None, "after": None},
        "b": {"before_present": True, "after_present": True, "before": False, "after": 0}}
    with pytest.raises(ValueError):
        p.rename_record({"a": 1, "b": 2}, {"a": "b"})
    with pytest.raises(ValueError):
        p.project_records([row], ["id"], maximum=0)
    with pytest.raises(ValueError):
        p.require_record_shape(row, required=["id"], allowed=["id"])
