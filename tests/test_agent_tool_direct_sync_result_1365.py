import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.agent_tools import AgentTool

def test_direct_typed_tool_rejects_coroutine_result():
    class Args(BaseModel):
        model_config=ConfigDict(extra="forbid")
        value:int
    async def handler(args):return args.value
    tool=AgentTool(Args,handler,lambda context,args:True)
    with pytest.raises(TypeError,match="synchronous"):tool.invoke({"value":1},None)
    assert AgentTool(Args,lambda args:args.value,lambda context,args:True).invoke({"value":2},None)==2
