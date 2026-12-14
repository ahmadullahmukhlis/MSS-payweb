from .core import Router

def nested_resource(router:Router,path,controller,*,parent_parameter,name,only=None):
    import re
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",parent_parameter):raise ValueError("Invalid parent parameter")
    if parent_parameter=="id":raise ValueError("Parent parameter conflicts with child ID")
    if not isinstance(path,str) or not path.startswith("/") or "{" in path or "}" in path:raise ValueError("Static path required")
    segments=path.strip("/").split("/")
    if len(segments)!=2 or any(not re.fullmatch(r"[A-Za-z0-9_-]+",x) for x in segments):raise ValueError("Expected /parents/children")
    actions={"index":("GET",""),"store":("POST",""),"show":("GET","/{id}"),"update":("PUT","/{id}"),"destroy":("DELETE","/{id}"),"partial_update":("PATCH","/{id}")}
    selected=tuple(a for a in actions if a!="partial_update" or callable(getattr(controller,a,None))) if only is None else tuple(only)
    if len(set(selected))!=len(selected) or not all(a in actions and callable(getattr(controller,a,None)) for a in selected):raise ValueError("Invalid actions")
    prefix="/"+segments[0]+"/{"+parent_parameter+"}/"+segments[1]
    for action in selected:
        method,suffix=actions[action]
        router.add_api_route(prefix+suffix,getattr(controller,action),methods=[method],name=name+"."+action)
    return router
