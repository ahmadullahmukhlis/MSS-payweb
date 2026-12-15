import pytest
from pyweb.validation import Validator,ValidationError

def test_required_with():
    v=Validator({"a":"string","b":"string","c":"required_with:a,b|string"})
    assert v.validate({})=={}
    with pytest.raises(ValidationError):v.validate({"a":"yes"})
    assert v.validate({"a":"yes","c":"ok"})=={"a":"yes","c":"ok"}

def test_required_with_all():
    v=Validator({"a":"string","b":"string","c":"required_with_all:a,b|string"})
    assert v.validate({"a":"yes"})=={"a":"yes"}
    with pytest.raises(ValidationError):v.validate({"a":"yes","b":"yes"})
