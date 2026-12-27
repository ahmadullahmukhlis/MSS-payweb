import pytest
from pyweb.mcp_server import Tool, Resource, registration_plan

@pytest.mark.parametrize("options",[{"tools":{}},{"tools":None},{"resources":[Resource("file://a\x7f",lambda:1)]},{"tools":[Tool("read",lambda:1,"é"*2049)]},{"tools":[Tool("read",lambda:1,"bad\x7f")]}])
def test_invalid_registration(options):
    with pytest.raises(ValueError): registration_plan("server",**options)

def test_valid_registration():
    assert registration_plan("server",tools=[Tool("read",lambda:1,"ok")])["name"]=="server"
