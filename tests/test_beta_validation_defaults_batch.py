import pytest
from pyweb.validation import Validator

def test_validate_batch_with_defaults():
    validator = Validator({"name": "required|string"})
    assert validator.validate_batch_with_defaults(iter([{}, {"name": "B"}]), {"name": "A"}) == [{"name": "A"}, {"name": "B"}]
    with pytest.raises(ValueError):
        validator.validate_batch_with_defaults([], {"unknown": "A"})
    with pytest.raises(ValueError):
        validator.validate_batch_with_defaults([{}, {}], {"name": "A"}, maximum=1)
    assert validator.validate_batch_with_defaults([], {}) == []
