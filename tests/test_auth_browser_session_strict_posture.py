from pyweb.auth_browser_session_security_summary import session_policy_gaps
import pytest

@pytest.mark.parametrize("ttl",[None,0,-1,True,3601,"3600"])
def test_invalid_configuration(ttl):
    flags={"email_verified":True,"mfa_enabled":True}
    assert session_policy_gaps(flags,{"secure_cookie":True,"configured_ttl":ttl})==("configured_ttl",)

def test_valid_configuration():
    assert session_policy_gaps({"email_verified":True,"mfa_enabled":True},{"secure_cookie":True,"configured_ttl":3600})==()
