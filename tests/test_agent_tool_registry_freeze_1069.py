import pytest
from unittest.mock import Mock
from pyweb.agent_tools import Agent

def test_validated_registry_is_not_mutable():
    provider=Mock()
    provider.complete.return_value='{"answer":"ok"}'
    supplied={"lookup":lambda:42}
    agent=Agent(provider,supplied)
    supplied["new"]=lambda:0
    assert "new" not in agent.tools
    with pytest.raises(TypeError):agent.tools["new"]=lambda:0
    assert agent.run("question")=="ok"
