import pytest
from pyweb.validation import cross_field_rules, cross_field_errors


def test_cross_field_inventory_rejects_invalid_shapes_before_callback():
    calls = []
    def check(values):
        calls.append(values)
        return True
    valid = {"fields": ["a", "b"], "check": check, "message": "Invalid values"}
    for invalid in ({None: valid}, {"": valid}, {"rule": None},
                    {"rule": {"fields": ["a"], "check": check}},
                    {"rule": {**valid, "extra": True}}):
        with pytest.raises(ValueError, match="Invalid cross-field rule inventory"):
            cross_field_errors({"a": 1, "b": 2}, invalid)
    assert calls == []
    assert cross_field_rules({"rule": valid})["rule"]["fields"] == ("a", "b")
    assert cross_field_errors({"a": 1, "b": 2}, {"rule": valid}) == {}
    assert calls == [{"a": 1, "b": 2}]
