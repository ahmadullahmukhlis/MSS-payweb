from .agent_tools import AgentTool
def projected_tool(schema,handler,authorize,*,fields,description=""):
    names=tuple(fields)
    if not names or len(set(names))!=len(names) or any(not isinstance(n,str) or not n or n in ("__proto__","constructor","prototype") for n in names):raise ValueError("Invalid output fields")
    def execute(data):
        value=handler(data)
        if not isinstance(value,dict):raise TypeError("Expected tool result mapping")
        return {name:value[name] for name in names}
    return AgentTool(schema,execute,lambda context,data:authorize(context,data) is True,description)
