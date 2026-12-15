import pytest
from pyweb.validation import Validator

def test_invalid_schema_configuration():
    for policy in ("false",1,None):
        with pytest.raises(ValueError):Validator({},reject_unknown=policy)
    with pytest.raises(TypeError):Validator([])
    for field in ("",1,"_payload"):
        with pytest.raises(ValueError):Validator({field:"string"})
    assert Validator({"name":"string"},reject_unknown=False).validate({"name":"A","extra":1})=={"name":"A"}
