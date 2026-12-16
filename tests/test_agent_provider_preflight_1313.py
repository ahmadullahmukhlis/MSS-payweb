import pytest
from pyweb.agent_tools import Agent

def test_agent_requires_provider_interface():
    for provider in (None,object(),{"complete":lambda messages:""}):
        with pytest.raises(TypeError):Agent(provider)
    class Provider:
        def complete(self,messages):return '{"answer":"ok"}'
    assert Agent(Provider()).run("Hello")=="ok"
