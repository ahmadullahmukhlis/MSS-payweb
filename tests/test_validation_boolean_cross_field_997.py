import pytest
from pyweb.validation import Validator,ValidationError

def test_prohibits_and_missing_with():
    v=Validator({"a":"prohibits:b,c","b":"string","c":"string"})
    assert v.validate({"a":"x"})=={"a":"x"}
    with pytest.raises(ValidationError):v.validate({"a":"x","b":"y"})
    m=Validator({"a":"missing_with:b","b":"string"})
    assert m.validate({"b":"y"})=={"b":"y"}
    with pytest.raises(ValidationError):m.validate({"a":"x","b":"y"})
