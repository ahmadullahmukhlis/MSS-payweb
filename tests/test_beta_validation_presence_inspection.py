import pytest
from pyweb.validation import Validator


@pytest.mark.parametrize("method", ["required_for", "missing_required"])
def test_presence_inspection_rejects_non_boolean_predicate(method):
    validator = Validator({"name": "string"})
    present, _ = validator.presence["name"]
    validator.presence["name"] = (present, (lambda data: 1,))
    with pytest.raises(TypeError, match="return bool"):
        getattr(validator, method)({})
