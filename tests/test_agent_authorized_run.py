import pytest
from pyweb.agent_tools import Agent

class Provider:
    def complete(self,messages):return '{"answer":"ok"}'

def test_authorized_run():
    agent=Agent(Provider())
    assert agent.run_authorized("q",[],authorize=lambda c,n:True)=="ok"
    with pytest.raises(PermissionError):agent.run_authorized("q",[],authorize=lambda c,n:1)
    with pytest.raises(TypeError):agent.run_authorized("q",[],authorize=None)
    async def policy(c,n):return True
    with pytest.raises(TypeError):agent.run_authorized("q",[],authorize=policy)
