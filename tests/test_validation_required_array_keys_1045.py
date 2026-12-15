import pytest
from pyweb.validation import Validator,ValidationError

def test_array_key_contract():
    v=Validator({"data":"required|required_array_keys:id|allowed_array_keys:id,name"})
    assert v.validate({"data":{"id":None}})=={"data":{"id":None}}
    for item in ({"name":"A"},{"id":1,"secret":2},[1]):
        with pytest.raises(ValidationError):v.validate({"data":item})
    with pytest.raises(ValueError):Validator({"data":"required_array_keys:id,"})
