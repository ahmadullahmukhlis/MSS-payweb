import pytest
from fastapi import HTTPException
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal
def test_exclusive():
    m=AuthManager().register("api",CallbackGuard(lambda r:Principal(1,{}))).register("other",CallbackGuard(lambda r:None))
    assert m.require_exclusive("api","other")(None).id==1
    m.register("third",CallbackGuard(lambda r:Principal(1,{})))
    with pytest.raises(HTTPException):m.require_exclusive("api","third")(None)
    with pytest.raises(ValueError):m.require_exclusive("api")
