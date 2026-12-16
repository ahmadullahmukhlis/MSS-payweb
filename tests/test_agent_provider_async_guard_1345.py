import pytest
from pyweb.agent_tools import Agent

def test_async_provider_result_is_rejected():
    class Provider:
        async def complete(self,messages):return '{"answer":"ok"}'
    with pytest.raises(TypeError,match="synchronous"):Agent(Provider()).run("Hello")
