import pytest
from pyweb.validation import Validator


def test_named_batch_minimum():
    validator = Validator({"name": "required|string"})
    assert validator.validate_named_batch({"a": {"name": "A"}}, minimum=1) == {"a": {"name": "A"}}
    assert validator.validate_named_batch({}, minimum=0) == {}
    with pytest.raises(ValueError, match="minimum"):
        validator.validate_named_batch({}, minimum=1)
    with pytest.raises(ValueError, match="minimum"):
        validator.validate_named_batch({}, maximum=1, minimum=2)
    with pytest.raises(ValueError, match="minimum"):
        validator.validate_named_batch({}, minimum=True)
