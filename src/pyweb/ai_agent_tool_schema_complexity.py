import json
from .agent_tools import Agent,AgentTool
def bounded_agent(provider,tools,*,max_schema_bytes=8192,**options):
    if type(max_schema_bytes) is not int or not 128<=max_schema_bytes<=65536:raise ValueError("Invalid schema budget")
    for name,tool in tools.items():
        if not isinstance(tool,AgentTool):raise TypeError("Typed tool required")
        if len(json.dumps(tool.schema.model_json_schema(),ensure_ascii=False).encode())>max_schema_bytes:raise ValueError("Tool schema exceeds budget: "+name)
    return Agent(provider,tools,require_typed=True,**options)

def validate_limits(max_bytes,max_nodes,max_depth):
    if type(max_bytes) is not int or not 128<=max_bytes<=65536 or type(max_nodes) is not int or not 1<=max_nodes<=10000 or type(max_depth) is not int or not 1<=max_depth<=64:raise ValueError("Invalid schema limits")
    return max_bytes,max_nodes,max_depth

def schema_metrics(schema,*,max_nodes=1000,max_depth=32):
    validate_limits(128,max_nodes,max_depth)
    stack=[(schema,1)];nodes=0;depth=0
    while stack:
        value,level=stack.pop();nodes+=1;depth=max(depth,level)
        if nodes>max_nodes or level>max_depth:raise ValueError("Schema complexity exceeded")
        children=list(value.values()) if isinstance(value,dict) else value if isinstance(value,list) else ()
        if len(children)>max_nodes-nodes-len(stack):raise ValueError("Schema complexity exceeded")
        stack.extend((child,level+1) for child in children)
    return {"nodes":nodes,"depth":depth}

def tool_schema_report(tool,*,max_bytes=8192,max_nodes=1000,max_depth=32):
    validate_limits(max_bytes,max_nodes,max_depth)
    if not isinstance(tool,AgentTool):raise TypeError("Typed tool required")
    schema=tool.schema.model_json_schema();metrics=schema_metrics(schema,max_nodes=max_nodes,max_depth=max_depth)
    size=len(json.dumps(schema,ensure_ascii=False,allow_nan=False).encode())
    if size>max_bytes:raise ValueError("Schema exceeds byte budget")
    return {**metrics,"bytes":size}

def validate_tools(tools):
    import re
    if not isinstance(tools,dict) or len(tools)>32 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}",n) or not isinstance(t,AgentTool) for n,t in tools.items()):raise ValueError("Invalid tool registry")
    return dict(tools)

def catalog_report(tools,**limits):
    validate_tools(tools)
    reports={n:tool_schema_report(t,**limits) for n,t in tools.items()}
    return {"count":len(reports),"schema_bytes":sum(r["bytes"] for r in reports.values()),"tools":reports}

def require_catalog_budget(tools,*,max_total=32768,**limits):
    if type(max_total) is not int or not 128<=max_total<=262144:raise ValueError("Invalid catalog budget")
    report=catalog_report(tools,**limits)
    if report["schema_bytes"]>max_total:raise ValueError("Catalog exceeds budget")
    return report

def select_tools(tools,names):
    tools=validate_tools(tools)
    if not isinstance(names,(tuple,list)) or len(names)>32 or any(not isinstance(n,str) or n not in tools for n in names) or len(set(names))!=len(names):raise ValueError("Invalid tool selection")
    return {n:tools[n] for n in names}

def schema_digest(tool):
    import hashlib
    tool_schema_report(tool)
    raw=json.dumps(tool.schema.model_json_schema(),sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
    return hashlib.sha256(raw).hexdigest()

def catalog_changes(previous,current):
    a,b=map(validate_tools,(previous,current))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(n for n in a.keys()&b.keys() if schema_digest(a[n])!=schema_digest(b[n])))}

def complexity_bounded_agent(provider,tools,*,max_bytes=8192,max_nodes=1000,max_depth=32,max_total=32768,**options):
    require_catalog_budget(tools,max_total=max_total,max_bytes=max_bytes,max_nodes=max_nodes,max_depth=max_depth)
    return bounded_agent(provider,tools,max_schema_bytes=max_bytes,**options)
