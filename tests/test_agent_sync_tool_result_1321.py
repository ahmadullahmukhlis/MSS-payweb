import pytest
from pyweb.agent_tools import Agent

def test_agent_rejects_async_legacy_tools():
    class Provider:
        def complete(self,messages):return '{"tool":"lookup","arguments":{}}'
    async def lookup():return 42
    with pytest.raises(TypeError,match="synchronous"):Agent(Provider(),{"lookup":lookup}).run("Lookup")
