import pytest
from pyweb.validation import Validator, ValidationError


def test_nested_named_records_use_escaped_paths():
    validator = Validator({"name": "required|string"})
    assert validator.validate_named_at({"rows": {"a": {"name": "Alice"}}}, "rows") == {"a": {"name": "Alice"}}
    with pytest.raises(ValidationError) as exc:
        validator.validate_named_at({"a/b": {"x~y": {}}}, "a/b")
    assert set(exc.value.errors) == {"/a~1b/x~0y/name"}
    with pytest.raises(ValidationError) as exc:
        validator.validate_named_at({}, "rows")
    assert "/rows" in exc.value.errors
