import pytest
from pyweb.validation import Validator, ValidationError


def test_nested_selection_order_and_defaults():
    validator = Validator({"name": "required|string"})
    result = validator.validate_named_at(
        {"rows": {"b": {"full_name": "B"}, "a": {}}}, "rows",
        identifiers=["a", "b"], aliases={"full_name": "name"},
        defaults={"name": "A"})
    assert list(result) == ["a", "b"]
    assert result == {"a": {"name": "A"}, "b": {"name": "B"}}


def test_nested_selection_errors():
    validator = Validator({"name": "required|string"})
    with pytest.raises(ValidationError) as exc:
        validator.validate_named_at(
            {"a/b": {"extra": {}}}, "a/b", identifiers=["x/y"])
    assert set(exc.value.errors) == {"/a~1b/x~1y", "/a~1b/extra"}


def test_nested_selection_empty_and_default_behavior():
    validator = Validator({"name": "required|string"})
    assert validator.validate_named_at({"rows": {}}, "rows", identifiers=[]) == {}
    assert validator.validate_named_at({"rows": {"a": {"name": "A"}}}, "rows") == {
        "a": {"name": "A"}}
    with pytest.raises(ValueError):
        validator.validate_named_at({"rows": {}}, "rows", identifiers=["a", "a"])


def test_nested_selection_field_errors():
    validator = Validator({"name": "required|string"})
    with pytest.raises(ValidationError) as exc:
        validator.validate_named_at({"rows": {"a": {}}}, "rows", identifiers=["a"])
    assert "/rows/a/name" in exc.value.errors
