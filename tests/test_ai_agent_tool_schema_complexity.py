import pytest
from pydantic import BaseModel,ConfigDict,Field
from pyweb.agent_tools import AgentTool
from pyweb.ai_agent_tool_schema_complexity import bounded_agent
class Input(BaseModel):
    model_config=ConfigDict(extra="forbid")
    name:str=Field(description="x"*200)
def test_schema():
    tool=AgentTool(Input,lambda d:d.name,lambda c,d:True)
    with pytest.raises(ValueError):bounded_agent(object(),{"lookup":tool},max_schema_bytes=128)
    assert "lookup" in bounded_agent(object(),{"lookup":tool}).tools
