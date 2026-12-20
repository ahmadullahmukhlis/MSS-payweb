import pytest
from pyweb.http_method_override import resolve_method

def test_override():
    assert resolve_method("POST",{"X-HTTP-Method-Override":"DELETE"})=="POST"
    assert resolve_method("POST",{"X-HTTP-Method-Override":"PATCH"},enabled=True)=="PATCH"
    assert resolve_method("GET",{"X-HTTP-Method-Override":"DELETE"},enabled=True)=="GET"
    assert resolve_method("POST",{},enabled=True)=="POST"
    with pytest.raises(ValueError): resolve_method("POST",{"X-HTTP-Method-Override":"GET"},enabled=True)
