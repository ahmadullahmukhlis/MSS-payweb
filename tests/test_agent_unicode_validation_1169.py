from unittest.mock import Mock
import pytest
from pyweb.agent_tools import Agent

def test_agent_rejects_unpaired_surrogate():
    provider=Mock()
    provider.complete.return_value=r'{"answer":"\ud800"}'
    with pytest.raises(ValueError,match="Invalid model output"):Agent(provider).run("Hello")
    provider.complete.return_value='{"answer":"سلام"}'
    assert Agent(provider).run("Hello")=="سلام"
