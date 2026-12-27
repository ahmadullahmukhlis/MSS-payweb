import pytest
from pyweb.agent_tools import Agent,AgentTool
from pydantic import BaseModel,ConfigDict
class Args(BaseModel):
    model_config=ConfigDict(extra="forbid")
    value:str
class P:
    def complete(self,m):raise AssertionError()
def test_invoke():
    a=Agent(P(),{"read":AgentTool(Args,lambda a:a.value,lambda c,a:c=="yes")})
    assert a.invoke_typed("read",{"value":"ok"},context="yes")=="ok"
    with pytest.raises(PermissionError):a.invoke_typed("read",{"value":"ok"})
