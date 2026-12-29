import pytest
from pyweb.request_input import RequestInput
from pyweb.validation import ValidationError


def test_nested_validation_reports_required_and_invalid_objects():
    rules = {"name": "required|string"}
    for payload in ({}, {"user": None}, {"user": []}, {"user": {"": "Ada"}}):
        with pytest.raises(ValidationError) as exc:
            RequestInput(payload).validated_nested("user", rules)
        assert "user" in exc.value.errors
    with pytest.raises(ValidationError) as exc:
        RequestInput({"user": {}}).validated_nested("user", rules)
    assert "user.name" in exc.value.errors
    assert RequestInput({"user": {"name": "Ada"}}).validated_nested("user", rules).all() == {"name": "Ada"}
