import pytest
from pyweb.validation import Validator, ValidationError


def test_nested_alias_validation():
    validator = Validator({"name": "required|string"})
    aliases = {"full_name": "name"}
    assert validator.validate_named_at({"rows": {"x": {"full_name": "Alice"}}}, "rows", aliases=aliases) == {"x": {"name": "Alice"}}
    with pytest.raises(ValidationError) as exc:
        validator.validate_named_at({"rows": {"a/b": {"name": "Bob", "full_name": "Alice"}}}, "rows", aliases=aliases)
    assert "/rows/a~1b" in exc.value.errors
