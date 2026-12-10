from .agent_tools import Agent,AgentTool
class AgentRegistry:
    def __init__(self,provider,tools,authorize,**options):
        if not callable(authorize) or any(not isinstance(t,AgentTool) for t in tools.values()):raise TypeError("Typed tools and policy required")
        self.provider,self.tools,self.authorize,self.options=provider,dict(tools),authorize,dict(options)
    def for_principal(self,principal):
        visible={name:tool for name,tool in self.tools.items() if self.authorize(principal,name) is True}
        return Agent(self.provider,visible,require_typed=True,**self.options)
    def run(self,principal,question):
        return self.for_principal(principal).run(question,context=principal)
