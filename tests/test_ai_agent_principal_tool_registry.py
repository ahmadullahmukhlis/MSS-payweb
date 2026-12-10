import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.agent_tools import AgentTool
from pyweb.ai_agent_principal_tool_registry import AgentRegistry
class Input(BaseModel):
    model_config=ConfigDict(extra="forbid")
    id:int
def test_registry():
    class Provider:
        def complete(self,messages):return '{"tool":"private","arguments":{"id":1}}'
    calls=[]
    tool=AgentTool(Input,lambda data:calls.append(data.id),lambda context,data:True)
    registry=AgentRegistry(Provider(),{"private":tool},lambda principal,name:principal=="admin")
    assert not registry.for_principal("guest").tools
    with pytest.raises(ValueError):registry.run("guest","question")
    assert calls==[]
