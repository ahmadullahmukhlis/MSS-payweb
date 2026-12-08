import pytest
from httpx import Response
from pyweb.security_response_secret_assertion import assert_no_secrets
def test_exposure():
    assert_no_secrets(Response(200,json={"ok":True}),["synthetic-secret"])
    with pytest.raises(AssertionError):assert_no_secrets(Response(200,headers={"x-debug":"synthetic-secret"}),["synthetic-secret"])
