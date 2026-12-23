
import pytest
from pydantic import BaseModel, ConfigDict
from pyweb.agent_tools import Agent, AgentTool
from pyweb.ai_testing import FakeProvider

class Args(BaseModel):
    model_config=ConfigDict(extra="forbid")
    value:int

def test_capabilities():
    provider=FakeProvider(completions=['{"answer":"ok"}'])
    typed=AgentTool(Args,lambda a:a.value,lambda ctx,a:ctx=="allowed")
    agent=Agent(provider,{"read":typed,"legacy":lambda:None})
    assert agent.require_tools(["read"])==("read",)
    assert agent.legacy_tool_names()==("legacy",)
    assert set(agent.selected_schemas(["read"]))=={"read"}
    assert agent.schema_sizes()["read"]>0
    limited=agent.restricted(["read"],max_steps=2,max_tool_calls=1)
    assert limited.budgets()["tool_calls"]==1
    assert limited.tools["read"] is typed
    assert agent.without_tools(["legacy"]).tool_names()==("read",)
    assert agent.typed_only().tool_names()==("read",)
    assert agent.no_tools().budgets()["tool_calls"]==0
    assert agent.run_selected("hello",["read"])=="ok"
    assert agent.capability_report()["tools"]["legacy"]["typed"] is False
    with pytest.raises(ValueError):
        agent.restricted(["read"],max_steps=10)
    with pytest.raises(LookupError):
        agent.require_tools(["unknown"])

def test_restricted_tool_cannot_be_invoked():
    provider=FakeProvider(completions=['{"tool":"hidden","arguments":{}}'])
    agent=Agent(provider,{"hidden":lambda:pytest.fail("unexpected invocation")})
    with pytest.raises(ValueError):
        agent.no_tools().run("test")
