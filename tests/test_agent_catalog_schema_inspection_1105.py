from unittest.mock import Mock
from pydantic import BaseModel,ConfigDict
from pyweb.agent_tools import Agent,AgentTool

class Args(BaseModel):
    model_config=ConfigDict(extra="forbid")
    query:str

def test_schema_snapshot_is_independent_and_inert():
    provider=Mock()
    handler=Mock()
    tool=AgentTool(Args,handler,lambda context,data:True,"Lookup")
    agent=Agent(provider,{"lookup":tool})
    catalog=agent.tool_schemas()
    assert catalog["lookup"]["arguments"]["additionalProperties"] is False
    assert catalog["lookup"]["description"]=="Lookup"
    catalog.clear()
    assert "lookup" in agent.tool_schemas()
    handler.assert_not_called()
    provider.complete.assert_not_called()
