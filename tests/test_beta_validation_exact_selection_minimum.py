import pytest
from pyweb.validation import Validator

def test_named_selection_minimum():
    validator = Validator({"name": "required|string"})
    assert validator.validate_named_selection({"a": {"name": "A"}}, ["a"], minimum=1) == {"a": {"name": "A"}}
    assert validator.validate_named_selection({}, []) == {}
    with pytest.raises(ValueError, match="minimum"):
        validator.validate_named_selection({}, [], minimum=1)
    with pytest.raises(ValueError, match="minimum"):
        validator.validate_named_selection({}, [], minimum=True)
