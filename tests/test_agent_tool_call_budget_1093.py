from unittest.mock import Mock
import pytest
from pyweb.agent_tools import Agent

def test_tool_budget_stops_before_extra_invocation():
    provider=Mock();tool=Mock(return_value={"ok":True})
    provider.complete.side_effect=['{"tool":"lookup","arguments":{}}','{"tool":"lookup","arguments":{}}']
    agent=Agent(provider,{"lookup":tool},max_steps=4,max_tool_calls=1)
    with pytest.raises(ValueError,match="tool call budget"):agent.run("question")
    tool.assert_called_once_with()
    provider.complete.side_effect=['{"answer":"ok"}']
    assert Agent(provider,max_tool_calls=0).run("question")=="ok"
