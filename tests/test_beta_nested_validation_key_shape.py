import pytest
from pyweb.validation import Validator, ValidationError


def test_nested_object_selector_validation():
    validator = Validator({"name": "required|string"})
    for key in (None, [], "", "user.name"):
        with pytest.raises(ValueError, match="single object field name"):
            validator.validate_at({}, key)
    assert validator.validate_at({"user": {"name": "Ada"}}, "user") == {"name": "Ada"}
    with pytest.raises(ValidationError) as failure:
        validator.validate_at({"user": {}}, "user")
    assert "user.name" in failure.value.errors
    with pytest.raises(ValidationError):
        validator.validate_at([], "user")
