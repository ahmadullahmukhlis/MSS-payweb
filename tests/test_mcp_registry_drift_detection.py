import pytest
from pyweb.mcp_server import Tool,Resource,Prompt,registration_plan,registration_changes,require_no_new_capabilities

def test_drift():
    fn=lambda:1
    old=registration_plan("server",tools=[Tool("read",fn,"old")],resources=[Resource("file://docs",fn)])
    new=registration_plan("server",tools=[Tool("read",fn,"new")],prompts=[Prompt("help",fn)])
    report=registration_changes(old,new)
    assert report["tools"]["description_changed"]==("read",)
    assert report["resources"]["removed"]==("file://docs",)
    assert report["prompts"]["added"]==("help",)
    with pytest.raises(PermissionError): require_no_new_capabilities(old,new)
    assert require_no_new_capabilities(old,old)["tools"]["added"]==()
