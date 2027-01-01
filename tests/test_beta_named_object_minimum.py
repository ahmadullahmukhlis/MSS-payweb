import pytest
from pyweb.validation import Validator, ValidationError


def test_named_object_minimum(tmp_path):
    validator = Validator({"name": "required|string"})
    row = {"name": "A"}
    assert validator.validate_named_at({"rows": {"a": row}}, "rows", minimum=1, maximum=1) == {"a": row}
    assert validator.validate_named_at({"rows": {}}, "rows") == {}
    with pytest.raises(ValidationError) as exc:
        validator.validate_named_at({"a/b": {}}, "a/b", minimum=1)
    assert "/a~1b" in exc.value.errors


@pytest.mark.parametrize("minimum", [-1, True, 1.5, 3])
def test_invalid_named_minimum(minimum):
    validator = Validator({"name": "required|string"})
    with pytest.raises(ValueError, match="Invalid named batch minimum"):
        validator.validate_named_at({"rows": {}}, "rows", maximum=2, minimum=minimum)


def test_minimum_preserves_selection_and_field_validation():
    validator = Validator({"name": "required|string"})
    with pytest.raises(ValidationError) as exc:
        validator.validate_named_at({"rows": {"a": {}}}, "rows", minimum=1, identifiers=["a"])
    assert "/rows/a/name" in exc.value.errors
    assert validator.validate_named_at({"rows": {"a": {}}}, "rows", minimum=1,
                                       identifiers=["a"], defaults={"name": "A"}) == {"a": {"name": "A"}}
