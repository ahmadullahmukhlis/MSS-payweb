import pytest
from pydantic import BaseModel,ConfigDict
from pyweb.agent_tools import AgentTool

def test_async_tool_authorization_is_rejected():
    class Args(BaseModel):
        model_config=ConfigDict(extra="forbid")
        value:int
    async def authorize(context,args):return True
    def handler(args):pytest.fail("Handler must not execute")
    tool=AgentTool(Args,handler,authorize)
    with pytest.raises(TypeError,match="synchronous"):tool.invoke({"value":1},None)
