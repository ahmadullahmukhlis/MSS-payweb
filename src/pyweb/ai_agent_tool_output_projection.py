from .agent_tools import AgentTool
def projected_tool(schema,handler,authorize,*,fields,description=""):
    names=tuple(fields)
    if not names or len(set(names))!=len(names) or any(not isinstance(n,str) or not n or n in ("__proto__","constructor","prototype") for n in names):raise ValueError("Invalid output fields")
    def execute(data):
        value=handler(data)
        if not isinstance(value,dict):raise TypeError("Expected tool result mapping")
        return {name:value[name] for name in names}
    return AgentTool(schema,execute,lambda context,data:authorize(context,data) is True,description)

def validate_fields(fields):
    from itertools import islice
    if isinstance(fields,str):raise ValueError("Expected field selection")
    names=tuple(islice(fields,101))
    if not names or len(names)>100 or any(not isinstance(n,str) or not 1<=len(n)<=128 or n in ("__proto__","constructor","prototype") or any(ord(c)<32 for c in n) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid output fields")
    return names

def validate_output_budget(max_bytes):
    if type(max_bytes) is not int or not 1<=max_bytes<=32768:raise ValueError("Invalid output budget")
    return max_bytes

def project_output(value,fields,*,max_bytes=12000):
    import json
    names=validate_fields(fields);validate_output_budget(max_bytes)
    if not isinstance(value,dict) or any(n not in value for n in names):raise ValueError("Missing output fields")
    raw=json.dumps({n:value[n] for n in names},ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
    if len(raw)>max_bytes:raise ValueError("Output exceeds budget")
    return json.loads(raw)

def projection_report(value,fields,**limits):
    import json
    result=project_output(value,fields,**limits)
    return {"fields":tuple(result),"bytes":len(json.dumps(result,ensure_ascii=False,separators=(",",":")).encode())}

def project_rows(rows,fields,*,max_items=100,max_bytes=12000):
    import json
    from itertools import islice
    validate_output_budget(max_bytes);fields=validate_fields(fields)
    if type(max_items) is not int or not 1<=max_items<=1000:raise ValueError("Invalid row budget")
    result=[]
    for row in islice(rows,max_items+1):
        if len(result)>=max_items:raise ValueError("Too many rows")
        result.append(project_output(row,fields,max_bytes=max_bytes))
    if len(json.dumps(result,ensure_ascii=False,separators=(",",":")).encode())>max_bytes:raise ValueError("Output exceeds budget")
    return result

def projection_handler(handler,fields,*,max_bytes=12000):
    if not callable(handler):raise TypeError("Handler required")
    fields=validate_fields(fields);validate_output_budget(max_bytes)
    def run(data):return project_output(handler(data),fields,max_bytes=max_bytes)
    return run

def strict_projected_tool(schema,handler,authorize,*,fields,max_bytes=12000,description=""):
    return AgentTool(schema,projection_handler(handler,fields,max_bytes=max_bytes),authorize,description)

def row_projection_handler(handler,fields,*,max_items=100,max_bytes=12000):
    if not callable(handler):raise TypeError("Handler required")
    fields=validate_fields(fields);validate_output_budget(max_bytes)
    if type(max_items) is not int or not 1<=max_items<=1000:raise ValueError("Invalid row budget")
    return lambda data:project_rows(handler(data),fields,max_items=max_items,max_bytes=max_bytes)

def strict_row_tool(schema,handler,authorize,*,fields,max_items=100,max_bytes=12000,description=""):
    return AgentTool(schema,row_projection_handler(handler,fields,max_items=max_items,max_bytes=max_bytes),authorize,description)

def projection_changes(previous,current):
    a,b=map(lambda v:set(validate_fields(v)),(previous,current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}
