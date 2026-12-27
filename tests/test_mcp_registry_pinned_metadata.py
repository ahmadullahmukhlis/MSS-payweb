import pytest
from pyweb.mcp_server import Tool,registration_plan,registration_fingerprint,require_registration_fingerprint
def test_pin():
    f=lambda:1
    a=registration_plan("server",tools=[Tool("a",f),Tool("b",f)])
    b=registration_plan("server",tools=[Tool("b",f),Tool("a",f)])
    assert require_registration_fingerprint(b,registration_fingerprint(a))
    with pytest.raises(PermissionError):require_registration_fingerprint(a,"0"*64)
    with pytest.raises(ValueError):require_registration_fingerprint(a,"bad")
