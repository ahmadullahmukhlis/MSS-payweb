import pytest
from pyweb.mcp_server import Tool,registration_plan,require_unchanged_capabilities
def test_metadata_review():
    f=lambda:1
    a=registration_plan("server",tools=[Tool("read",f,"old")])
    b=registration_plan("server",tools=[Tool("read",f,"new")])
    c=registration_plan("server")
    with pytest.raises(PermissionError):require_unchanged_capabilities(a,b)
    with pytest.raises(PermissionError):require_unchanged_capabilities(a,c)
    assert require_unchanged_capabilities(a,c,allow_removal=True)["tools"]["removed"]==("read",)
