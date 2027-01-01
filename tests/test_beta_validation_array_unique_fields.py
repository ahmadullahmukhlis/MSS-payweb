import pytest
from pyweb.validation import Validator, ValidationError

def test_unique_array_fields():
    validator = Validator({"name": "required|string"})
    assert validator.validate_array_at({"rows": [{"name": "a"}, {"name": "b"}]}, "rows", unique_fields=["name"]) == [{"name": "a"}, {"name": "b"}]
    with pytest.raises(ValidationError) as error:
        validator.validate_array_at({"rows": [{"name": "a"}, {"name": "a"}]}, "rows", unique_fields=["name"])
    assert "rows.1.name" in error.value.errors
    with pytest.raises(ValueError):
        validator.validate_array_at({"rows": []}, "rows", unique_fields=["unknown"])
