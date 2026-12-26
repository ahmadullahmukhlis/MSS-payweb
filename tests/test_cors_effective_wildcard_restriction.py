import pytest
from pyweb.http_cors_preflight_policy import CorsPolicyProvider,cors_policy_restrict,cors_preflight_report

def test_narrow_wildcards():
    origin="https://example.org"
    broad=CorsPolicyProvider([origin],methods=["*"],headers=["*"])
    narrow=cors_policy_restrict(broad,origins=[origin],methods=["POST"],headers=["X-Request-ID"])
    assert cors_preflight_report(narrow,origin,"POST",["x-request-id"])["allowed"]
    assert not cors_preflight_report(narrow,origin,"DELETE")["allowed"]
    with pytest.raises(ValueError):cors_policy_restrict(narrow,origins=[origin],methods=["*"],headers=["*"])
    with pytest.raises(ValueError):cors_policy_restrict(narrow,origins=["https://other.org"],methods=["POST"],headers=[])
