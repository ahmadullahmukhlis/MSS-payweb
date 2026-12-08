import pytest
from httpx import Response
from pyweb.security_api_response_header_contract import assert_security_headers
def test_contract():
    response=Response(200,headers={"X-Content-Type-Options":"nosniff","Cache-Control":"private, no-store","Strict-Transport-Security":"max-age=31536000"})
    assert assert_security_headers(response,require_no_store=True,require_hsts=True) is response
    with pytest.raises(AssertionError):assert_security_headers(Response(200))
    with pytest.raises(AssertionError):assert_security_headers(Response(200,headers={"X-Content-Type-Options":"nosniff","Strict-Transport-Security":"max-age=0"}),require_hsts=True)
