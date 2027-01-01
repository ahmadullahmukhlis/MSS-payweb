import pytest
from pyweb.validation import Validator, ValidationError

def test_nested_aliases():
    validator = Validator({"name": "required|string"})
    assert validator.validate_mapped_at({"record": {"label": "A"}}, "record", {"label": "name"}) == {"name": "A"}
    with pytest.raises(ValidationError) as error:
        validator.validate_mapped_at({"record": {}}, "record", {"label": "name"})
    assert "record.name" in error.value.errors
    with pytest.raises(ValidationError):
        validator.validate_mapped_at({"record": {"label": "A", "name": "B"}}, "record", {"label": "name"})
    with pytest.raises(ValueError):
        validator.validate_mapped_at({"record": {}}, "record", {"label": "unknown"})
