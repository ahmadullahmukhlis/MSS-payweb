import pytest
from pyweb.validation import Validator, ValidationError

def test_mapped_defaults():
    validator = Validator({"name": "required|string"})
    assert validator.validate_mapped_with_defaults({"label": "A"}, {"label": "name"}, {"name": "B"}) == {"name": "A"}
    assert validator.validate_mapped_with_defaults({}, {"label": "name"}, {"name": "B"}) == {"name": "B"}
    with pytest.raises(ValidationError):
        validator.validate_mapped_with_defaults({"label": "A", "name": "B"}, {"label": "name"}, {})
    with pytest.raises(ValueError):
        validator.validate_mapped_with_defaults({}, {}, {"unknown": "B"})
