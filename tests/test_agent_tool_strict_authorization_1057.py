import pytest
from pydantic import BaseModel,ConfigDict
from unittest.mock import Mock
from pyweb.agent_tools import AgentTool

class Args(BaseModel):
    model_config=ConfigDict(extra="forbid")
    value:int

@pytest.mark.parametrize("decision",[False,None,1,"yes",object()])
def test_tool_rejects_non_boolean_authorization(decision):
    handler=Mock()
    tool=AgentTool(Args,handler,lambda context,data:decision)
    with pytest.raises(PermissionError):tool.invoke({"value":7},None)
    handler.assert_not_called()

def test_explicit_true_authorizes():
    tool=AgentTool(Args,lambda args:args.value,lambda context,data:True)
    assert tool.invoke({"value":7},None)==7
