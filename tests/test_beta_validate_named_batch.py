import pytest
from pyweb.validation import Validator, ValidationError


def test_named_validation_uses_unambiguous_paths():
    validator = Validator({"name": "required|string"})
    assert validator.validate_named_batch({"a": {"name": "Alice"}}) == {"a": {"name": "Alice"}}
    with pytest.raises(ValidationError) as exc:
        validator.validate_named_batch({"a/b": {}, "a~b": None})
    assert set(exc.value.errors) == {"/a~1b/name", "/a~0b"}
