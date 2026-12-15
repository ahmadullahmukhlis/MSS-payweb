import pytest
from pyweb.validation import Validator,ValidationError

def test_required_without_all():
    v=Validator({"email":"string","phone":"string","contact":"required_without_all:email,phone|string"})
    with pytest.raises(ValidationError):v.validate({})
    assert v.validate({"phone":"123"})=={"phone":"123"}
    assert v.validate({"contact":"other"})=={"contact":"other"}
    with pytest.raises(ValidationError):v.validate({"email":" ","phone":""})
    with pytest.raises(ValueError):Validator({"a":"required_without_all:"})
