import pytest
from pyweb.validation import Validator


def test_conditional_rule_boolean_contract():
    validator = Validator({"name": "required_if:kind,person|string"})
    assert validator.validate({"kind": "person", "name": "Alice"}) == {"name": "Alice"}
    present, _ = validator.presence["name"]
    validator.presence["name"] = (present, (lambda data: 1,))
    with pytest.raises(TypeError, match="return bool"):
        validator.validate({"name": "Alice"})
