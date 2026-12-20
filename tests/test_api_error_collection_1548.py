import pytest
from pyweb.api_error_collection import FieldError,collect_errors

def test_errors():
    e=FieldError("email","required","Email is required")
    assert collect_errors([])=={}
    assert collect_errors([e,e])=={"email":[{"code":"required","message":"Email is required"}]}
    assert len(collect_errors([e,FieldError("email","format","Invalid email")])["email"])==2
    with pytest.raises(ValueError): FieldError("email","BAD","Invalid")
    with pytest.raises(ValueError): collect_errors([e,e],maximum=1)
    with pytest.raises(TypeError): collect_errors([{}])
