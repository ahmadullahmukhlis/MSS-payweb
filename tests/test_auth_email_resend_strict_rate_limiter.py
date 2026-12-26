from types import SimpleNamespace
import pytest
from fastapi import HTTPException
from pyweb.auth_email_verification_resend import resend_rate_require

@pytest.mark.parametrize("result",[False,1,"yes",None])
def test_invalid_rate_result(result):
    auth=SimpleNamespace(limiter=SimpleNamespace(allow=lambda key:result))
    with pytest.raises(HTTPException) as exc:resend_rate_require(auth,1)
    assert exc.value.status_code==429
    assert exc.value.headers["Cache-Control"]=="no-store"

def test_valid():
    auth=SimpleNamespace(limiter=SimpleNamespace(allow=lambda key:key=="verification-resend:1"))
    assert resend_rate_require(auth,1)==1
