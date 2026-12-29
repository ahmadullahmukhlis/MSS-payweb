import pytest
from pyweb.validation import Validator, ValidationError


@pytest.mark.parametrize("aliases", [{"x": []}, {"x": {}}, {"x": None}, {"": "name"}, {"x": "unknown"}])
def test_malformed_alias_targets_and_names(aliases):
    validator = Validator({"name": "required|string"})
    with pytest.raises(ValueError, match="Invalid aliases"):
        validator.validate_mapped({"x": "Ada"}, aliases)


def test_aliases_map_and_reject_collisions():
    validator = Validator({"name": "required|string"})
    assert validator.validate_mapped({"full_name": "Ada"}, {"full_name": "name"}) == {"name": "Ada"}
    with pytest.raises(ValidationError, match="Request validation failed") as caught:
        validator.validate_mapped({"full_name": "Ada", "name": "Other"}, {"full_name": "name"})
    assert "_payload" in caught.value.errors
