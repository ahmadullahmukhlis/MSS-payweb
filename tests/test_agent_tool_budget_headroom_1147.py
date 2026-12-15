from unittest.mock import Mock
from pyweb.agent_tools import Agent

def test_catalog_headroom_without_provider():
    provider=Mock()
    agent=Agent(provider,{"lookup":lambda:1},max_context_bytes=4096)
    assert agent.catalog_headroom()==4096-agent.catalog_bytes()
    provider.complete.assert_not_called()
