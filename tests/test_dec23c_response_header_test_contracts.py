from pyweb.security_api_response_header_contract import *
from starlette.responses import Response
def sample(**headers): return Response(headers=headers)

def test_assert_header_single():
    assert assert_header_single(sample(**{"X-Test":"one"}),"x-test")=="one"

def test_assert_no_sniff():
    assert assert_no_sniff(sample(**{"X-Content-Type-Options":"nosniff"})) is not None

def test_assert_frame_denial():
    assert assert_frame_denial(sample(**{"X-Frame-Options":"DENY"})) is not None

def test_assert_referrer_policy():
    assert assert_referrer_policy(sample(**{"Referrer-Policy":"no-referrer"}))=="no-referrer"

def test_assert_no_store():
    assert assert_no_store(sample(**{"Cache-Control":"private, no-store"})) is not None

def test_assert_no_server_details():
    assert assert_no_server_details(sample()) is not None

def test_assert_csp_present():
    assert assert_csp_present(sample(**{"Content-Security-Policy":"default-src 'none'"}))=="default-src 'none'"

def test_assert_permissions_denied():
    assert assert_permissions_denied(sample(**{"Permissions-Policy":"camera=(), microphone=()"}),["camera"]) is not None

def test_assert_cookie_attributes():
    assert assert_cookie_attributes(sample(**{"Set-Cookie":"sid=x; Secure; HttpOnly; SameSite=Lax"}),"sid") is not None

def test_assert_protected_response():
    assert assert_protected_response(sample(**{"X-Content-Type-Options":"nosniff","Cache-Control":"no-store"})) is not None
