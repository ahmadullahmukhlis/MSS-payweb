import pytest
from pyweb.auth_guards import AuthManager, CallbackGuard, Principal

def manager():
    return AuthManager().register("api",CallbackGuard(lambda r:Principal(1,{})))

def test_selection():
    m=manager()
    with pytest.raises(ValueError): m.register(None,CallbackGuard(lambda r:None))
    with pytest.raises(ValueError): m.resolve(None,"api","missing")
    with pytest.raises(ValueError): m.resolve(None,[])
    with pytest.raises(ValueError): m.require("missing")
    with pytest.raises(ValueError): m.optional("missing")
    assert m.resolve(None,"api").id==1
