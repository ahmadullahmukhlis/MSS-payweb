import pytest
from pyweb.mcp_server import Tool,registration_plan,namespace_tools
def test_namespace():
    f=lambda:1
    plan=registration_plan("server",tools=[Tool("read",f)])
    result=namespace_tools(plan,"docs")
    assert result["tools"][0].name=="docs_read"
    assert result["tools"][0].handler is f
    assert plan["tools"][0].name=="read"
    with pytest.raises(ValueError):namespace_tools(plan,"bad space")
