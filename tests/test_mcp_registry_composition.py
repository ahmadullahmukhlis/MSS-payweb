import pytest
from pyweb.mcp_server import Tool,registration_plan,compose_registrations
def test_compose():
    f=lambda:1
    a=registration_plan("a",tools=[Tool("read",f)])
    b=registration_plan("b",tools=[Tool("write",f)])
    assert len(compose_registrations("merged",a,b)["tools"])==2
    with pytest.raises(ValueError):compose_registrations("merged",a,a)
    with pytest.raises(ValueError):compose_registrations("merged")
