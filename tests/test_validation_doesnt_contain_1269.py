import pytest
from pyweb.validation import Validator

def test_doesnt_contain_rule():
    validator=Validator({"roles":"doesnt_contain:admin,root"})
    assert validator.passes({"roles":["reader"]})
    assert validator.passes({"roles":[]})
    assert validator.fails({"roles":["reader","admin"]})
    assert validator.fails({"roles":"reader"})
    with pytest.raises(ValueError):Validator({"roles":"doesnt_contain:admin,"})
