import pytest
from pyweb.agent_tools import Agent
def test_reject_ambiguous_agent_tool_pairs():
    from types import SimpleNamespace
    provider=SimpleNamespace(complete=lambda messages:pytest.fail("Unexpected provider call"))
    with pytest.raises(TypeError,match="Expected a mapping"):
        Agent(provider,[("lookup",lambda:1),("lookup",lambda:2)])
    with pytest.raises(TypeError,match="Expected provider"):
        Agent(None,{"lookup":lambda:1})
    agent=Agent(provider,{"lookup":lambda:1})
    assert set(agent.tool_schemas())=={"lookup"}
