import pytest
from pyweb.mcp_server import Tool, Resource, Prompt, registration_plan, restrict_registration

def test_restricted_registry():
    handler=lambda:1
    plan=registration_plan("server",tools=[Tool("read",handler),Tool("other",handler)],resources=[Resource("file://docs",handler)],prompts=[Prompt("help",handler)])
    result=restrict_registration(plan,tools=["read"],resources=["file://docs"],prompts=["help"])
    assert [t.name for t in result["tools"]]==["read"]
    assert len(result["resources"])==len(result["prompts"])==1
    assert restrict_registration(plan)["tools"]==()
    with pytest.raises(LookupError): restrict_registration(plan,tools=["missing"])
    with pytest.raises(ValueError): restrict_registration(plan,tools=["read","read"])
    with pytest.raises(TypeError): result["name"]="changed"
