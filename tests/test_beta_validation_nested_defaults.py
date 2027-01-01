import pytest
from pyweb.validation import Validator, ValidationError

def test_nested_defaults():
    validator = Validator({"name": "required|string"})
    assert validator.validate_at({"record": {}}, "record", defaults={"name": "A"}) == {"name": "A"}
    assert validator.validate_at({"record": {"name": "B"}}, "record", defaults={"name": "A"}) == {"name": "B"}
    with pytest.raises(ValidationError):
        validator.validate_at({}, "record", defaults={"name": "A"})
    with pytest.raises(ValueError):
        validator.validate_at({"record": {}}, "record", defaults={"unknown": "A"})
