import pytest
from pyweb.validation import Validator, ValidationError


@pytest.mark.parametrize("rule,blocked,allowed", [
    ("missing_if:mode,guest", {"mode":"guest"}, {"mode":"admin"}),
    ("missing_unless:mode,admin", {"mode":"guest"}, {"mode":"admin"}),
    ("missing_with:a,b", {"a":None}, {}),
    ("missing_with_all:a,b", {"a":None,"b":False}, {"a":None}),
])
def test_conditional_missing(rule, blocked, allowed):
    validator = Validator({"value": [rule, "nullable", "string"]})
    with pytest.raises(ValidationError) as error:
        validator.validate(dict(blocked, value=None))
    assert "value" in error.value.errors
    assert validator.validate(blocked) == {}
    assert validator.validate(dict(allowed, value="ok")) == {"value":"ok"}


def test_conditional_missing_schema():
    validator = Validator({"value": "missing_if:mode,guest", "other":"string"})
    assert validator.conditionally_missing_fields() == ("value",)
    with pytest.raises(ValueError):
        Validator({"value":"missing_if:mode"})
