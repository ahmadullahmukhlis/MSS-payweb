import pytest
from unittest.mock import Mock
from pyweb.agent_tools import Agent

def test_answer_budget_measures_utf8():
    provider=Mock()
    agent=Agent(provider,max_answer_bytes=4)
    provider.complete.return_value='{"answer":"éé"}'
    assert agent.run("question")=="éé"
    provider.complete.return_value='{"answer":"ééé"}'
    with pytest.raises(ValueError,match="answer budget"):agent.run("question")
    with pytest.raises(ValueError):Agent(provider,max_answer_bytes=True)
