import pytest
from pydantic import BaseModel, ConfigDict
from pyweb.agent_tools import AgentTool

class Args(BaseModel):
    model_config=ConfigDict(extra="forbid")
    value: str

@pytest.mark.parametrize("args", [None,{1:"a"},{"value":object()},{"value":float("nan")},{"value":"é"*17000}])
def test_direct_invocation_rejects_bad_arguments(args):
    def forbidden(*args):
        raise AssertionError("Callback reached")
    tool=AgentTool(Args,forbidden,forbidden)
    with pytest.raises(ValueError):
        tool.invoke(args,None)

def test_valid_arguments():
    tool=AgentTool(Args,lambda a:a.value,lambda c,a:True)
    assert tool.invoke({"value":"ok"},None)=="ok"
