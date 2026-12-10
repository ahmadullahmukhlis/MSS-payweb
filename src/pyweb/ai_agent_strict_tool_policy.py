from .agent_tools import AgentTool
def strict_tool(schema,handler,authorize,*,description=""):
    if not callable(authorize):raise TypeError("Policy required")
    return AgentTool(schema,handler,lambda context,data:authorize(context,data) is True,description)
