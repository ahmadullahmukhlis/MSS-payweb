import pytest
from pyweb.validation import Validator, ValidationError


@pytest.mark.parametrize("specs", [None, 123, b"string", {"string": False}, {"required": False}])
def test_invalid_rule_inventories_are_rejected(specs):
    with pytest.raises(TypeError, match="Expected rule string or iterable"):
        Validator({"name": specs})


def test_valid_rule_iterable_and_string_remain_supported():
    for specs in ("required|string", iter(["required", "string"])):
        validator = Validator({"name": specs})
        assert validator.validate({"name": "Ada"}) == {"name": "Ada"}
        with pytest.raises(ValidationError):
            validator.validate({})
