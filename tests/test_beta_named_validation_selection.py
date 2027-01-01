import pytest
from pyweb.validation import Validator, ValidationError


def test_exact_selection_order_and_defaults():
    validator = Validator({"name": "required|string"})
    result = validator.validate_named_selection(
        {"b": {"full_name": "B"}, "a": {}}, ["a", "b"],
        aliases={"full_name": "name"}, defaults={"name": "A"})
    assert list(result) == ["a", "b"]
    assert result == {"a": {"name": "A"}, "b": {"name": "B"}}


def test_missing_and_unexpected_selection():
    validator = Validator({"name": "required|string"})
    with pytest.raises(ValidationError) as exc:
        validator.validate_named_selection({"extra": {}}, ["a/b"])
    assert set(exc.value.errors) == {"/a~1b", "/extra"}


@pytest.mark.parametrize("identifiers", [["x", "x"], [""], [1], ["a\n"], "x"])
def test_invalid_selection(identifiers):
    with pytest.raises(ValueError):
        Validator({"name": "required|string"}).validate_named_selection({}, identifiers)


def test_empty_selection():
    assert Validator({"name": "required|string"}).validate_named_selection({}, []) == {}
