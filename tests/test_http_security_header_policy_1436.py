import pytest
from pyweb.http_security_header_policy import SecurityHeaderPolicy
def test_policy():
    assert SecurityHeaderPolicy().headers()["X-Frame-Options"]=="DENY"
    assert SecurityHeaderPolicy().headers()["X-Content-Type-Options"]=="nosniff"
    assert "Strict-Transport-Security" not in SecurityHeaderPolicy(hsts_seconds=60).headers()
    assert SecurityHeaderPolicy(hsts_seconds=60).headers(secure=True)["Strict-Transport-Security"]=="max-age=60"
    with pytest.raises(ValueError): SecurityHeaderPolicy(frame_options="bad")
