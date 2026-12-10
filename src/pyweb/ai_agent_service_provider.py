from .core import ServiceProvider
from .agent_tools import Agent,AgentTool
class AgentProvider(ServiceProvider):
    def __init__(self,provider,tools,*,max_steps=4):
        if any(not isinstance(tool,AgentTool) for tool in tools.values()):raise TypeError("Typed tools required")
        self.agent=Agent(provider,tools,max_steps=max_steps,require_typed=True)
    def register(self,container):
        container.instance(Agent,self.agent)
