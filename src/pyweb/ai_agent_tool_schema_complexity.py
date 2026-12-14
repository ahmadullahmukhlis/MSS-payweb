import json
from .agent_tools import Agent,AgentTool
def bounded_agent(provider,tools,*,max_schema_bytes=8192,**options):
    if type(max_schema_bytes) is not int or not 128<=max_schema_bytes<=65536:raise ValueError("Invalid schema budget")
    for name,tool in tools.items():
        if not isinstance(tool,AgentTool):raise TypeError("Typed tool required")
        if len(json.dumps(tool.schema.model_json_schema(),ensure_ascii=False).encode())>max_schema_bytes:raise ValueError("Tool schema exceeds budget: "+name)
    return Agent(provider,tools,require_typed=True,**options)
