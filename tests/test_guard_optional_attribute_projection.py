import pytest
from fastapi import HTTPException
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal,principal_optional_checked
def test_projection():
    m=AuthManager().register("api",CallbackGuard(lambda r:None))
    assert principal_optional_checked(m,["tenant"])(None) is None
    m.register("other",CallbackGuard(lambda r:Principal(1,{"tenant":"a","private":"b"})))
    assert principal_optional_checked(m,["tenant"],"other")(None)=={"id":1,"tenant":"a"}
    with pytest.raises(HTTPException):principal_optional_checked(m,["missing"],"other")(None)
