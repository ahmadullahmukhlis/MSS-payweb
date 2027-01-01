import pytest
from pyweb.validation import Validator, ValidationError

def test_mapped_batch():
    validator = Validator({"name": "required|string"})
    assert validator.validate_mapped_batch(iter([{"label": "A"}, {"label": "B"}]), {"label": "name"}) == [{"name": "A"}, {"name": "B"}]
    with pytest.raises(ValueError):
        validator.validate_mapped_batch([{"label": "A"}, {"label": "B"}], {"label": "name"}, maximum=1)
    with pytest.raises(ValueError):
        validator.validate_mapped_batch([], {"label": "unknown"})
    with pytest.raises(ValidationError):
        validator.validate_mapped_batch([{"label": "A", "name": "B"}], {"label": "name"})
