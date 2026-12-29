import pytest
from pyweb.validation import Validator, ValidationError


@pytest.mark.parametrize("method", ["validate_only", "validate_except"])
@pytest.mark.parametrize("key", [[], {}, None, 1, "unknown"])
def test_invalid_projection_keys(method, key):
    validator = Validator({"name": "required|string", "age": "integer"})
    with pytest.raises(ValueError, match="Unknown projection field"):
        getattr(validator, method)({"name": "Ada"}, key)


def test_projection_still_validates_full_payload():
    validator = Validator({"name": "required|string", "age": "required|integer"})
    assert validator.validate_only({"name": "Ada", "age": 20}, "name") == {"name": "Ada"}
    assert validator.validate_except({"name": "Ada", "age": 20}, "name") == {"age": 20}
    with pytest.raises(ValidationError):
        validator.validate_only({"name": "Ada"}, "name")
