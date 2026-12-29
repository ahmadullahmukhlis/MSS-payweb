import pytest
from pyweb.validation import Rule, Validator, ValidationError


@pytest.mark.parametrize("message", [None, [], "", " ", "x"*4097])
def test_invalid_custom_rule_message_rejected_before_validation(message):
    with pytest.raises(ValueError,match="Invalid rule message"):
        Validator({"name":[Rule(lambda value,data:False,message)]})


def test_custom_rule_message_preserved():
    validator=Validator({"name":[Rule(lambda value,data:value=="Ada","Invalid name.")]})
    assert validator.validate({"name":"Ada"})=={"name":"Ada"}
    with pytest.raises(ValidationError) as exc:
        validator.validate({"name":"Other"})
    assert exc.value.errors=={"name":["Invalid name."]}
