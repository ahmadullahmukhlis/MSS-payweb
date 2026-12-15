from unittest.mock import Mock
from pyweb.agent_tools import Agent
def test_catalog_bytes_without_model_calls():
    provider=Mock()
    agent=Agent(provider,{"lookup":lambda:1})
    assert agent.catalog_bytes()==len(agent.catalog.encode("utf-8"))
    provider.complete.assert_not_called()
