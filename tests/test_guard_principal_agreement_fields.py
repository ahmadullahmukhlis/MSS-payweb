import pytest
from fastapi import HTTPException
from pyweb.auth_guards import AuthManager,CallbackGuard,Principal
def test_agreement():
    m=AuthManager().register("api",CallbackGuard(lambda r:Principal(1,{"tenant":"a"}))).register("other",CallbackGuard(lambda r:Principal(1,{"tenant":"b"})))
    with pytest.raises(HTTPException):m.require_agreement_fields(["tenant"],"api","other")(None)
    with pytest.raises(ValueError):m.require_agreement_fields(["tenant"],"api")
