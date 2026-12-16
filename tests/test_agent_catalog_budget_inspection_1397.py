from pyweb.agent_tools import Agent
import pytest

class Provider:
    def complete(self,messages):return '{"answer":"ok"}'

@pytest.fixture
def agent():return Agent(Provider(),{"lookup":lambda:1},max_steps=3,max_tool_calls=2)

def test_names(agent):assert agent.tool_names()==("lookup",)

def test_membership(agent):
    assert agent.has_tool("lookup")
    assert not agent.has_tool("unknown")

def test_schema(agent):
    schema=agent.tool_schema("lookup")
    schema["description"]="changed"
    assert agent.tool_schema("lookup")["description"]!="changed"
    with pytest.raises(KeyError):agent.tool_schema("unknown")

def test_typed_names(agent):assert agent.typed_tool_names()==()

def test_budgets(agent):
    assert agent.budgets()=={"steps":3,"tool_calls":2,"context_bytes":65536,"tool_bytes":12000,"answer_bytes":50000}
