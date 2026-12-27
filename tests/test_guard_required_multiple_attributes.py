import pytest
from fastapi import HTTPException
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal
def test_attributes():
    m=AuthManager().register("api",CallbackGuard(lambda r:Principal(1,{"tenant":"a","verified":True})))
    assert m.require_attributes({"tenant":"a","verified":True})(None).id==1
    with pytest.raises(HTTPException):m.require_attributes({"verified":1})(None)
    with pytest.raises(HTTPException):m.require_attributes({"missing":None})(None)
    with pytest.raises(ValueError):m.require_attributes({"tenant":[]})
