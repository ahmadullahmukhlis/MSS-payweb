import pytest
from pyweb.agent_tools import Agent
def test_reject_ambiguous_agent_tool_pairs():
    with pytest.raises(TypeError):Agent(None,[("lookup",lambda:1),("lookup",lambda:2)])
    agent=Agent(None,{"lookup":lambda:1})
    assert set(agent.tool_schemas())=={"lookup"}
