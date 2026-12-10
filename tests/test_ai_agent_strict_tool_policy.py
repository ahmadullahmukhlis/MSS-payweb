import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.ai_agent_strict_tool_policy import strict_tool
class Input(BaseModel):
    model_config=ConfigDict(extra="forbid")
    id:int
def test_policy():
    calls=[]
    tool=strict_tool(Input,lambda data:calls.append(data.id),lambda ctx,data:1)
    with pytest.raises(PermissionError):tool.invoke({"id":1},"user")
    assert calls==[]
    allowed=strict_tool(Input,lambda data:data.id,lambda ctx,data:True)
    assert allowed.invoke({"id":2},"user")==2
