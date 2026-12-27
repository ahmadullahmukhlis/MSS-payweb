import pytest
from pyweb.authorization import Authorization

@pytest.mark.parametrize("method,args", [("grant",("bad role","read")),("revoke",("admin","bad permission")),("assign",(True,"admin")),("unassign",(0,"admin")),("roles",(True,))])
def test_invalid_rbac_input(method,args):
    with pytest.raises(ValueError):
        getattr(Authorization(None),method)(*args)
