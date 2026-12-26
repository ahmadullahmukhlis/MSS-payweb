from starlette.responses import Response
from pyweb.http_security_header_policy import SecurityHeaderPolicy

def test_duplicate_security_headers():
    policy=SecurityHeaderPolicy()
    response=policy.apply(Response(),secure=True)
    response.raw_headers.append((b"x-frame-options",b"SAMEORIGIN"))
    assert policy.audit(response.headers,secure=True)["mismatched"]==("X-Frame-Options",)
    response.headers["Strict-Transport-Security"]="max-age=100"
    policy.apply(response,secure=True)
    assert "strict-transport-security" not in response.headers
    assert policy.require(response.headers,secure=True)
