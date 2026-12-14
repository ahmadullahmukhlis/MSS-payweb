from pyweb.core import Application
from pyweb.agent_tools import Agent
from pyweb.ai_agent_service_provider import AgentProvider
def test_provider():
    class Provider:
        def complete(self,messages):return '{"answer":"ok"}'
    app=Application(providers=[AgentProvider(Provider(),{})])
    agent=app.container.resolve(Agent)
    assert agent.run("question",context={"id":1})=="ok"
