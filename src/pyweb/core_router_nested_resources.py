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

def nested_resource_prefix(path,parent_parameter):
    import re
    if not isinstance(path,str) or not re.fullmatch(r"/[A-Za-z0-9_-]+/[A-Za-z0-9_-]+",path) or not isinstance(parent_parameter,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",parent_parameter) or parent_parameter=="id": raise ValueError("Invalid nested resource")
    a,b=path.strip("/").split("/")
    return "/"+a+"/{"+parent_parameter+"}/"+b

def nested_resource_actions(controller,*,only=None):
    actions={"index":("GET",""),"store":("POST",""),"show":("GET","/{id}"),"update":("PUT","/{id}"),"destroy":("DELETE","/{id}"),"partial_update":("PATCH","/{id}")}
    if only is not None and not isinstance(only,(list,tuple)): raise ValueError("Invalid action selection")
    names=tuple(a for a in actions if a!="partial_update" or callable(getattr(controller,a,None))) if only is None else tuple(only)
    if not names or len(set(names))!=len(names) or any(a not in actions or not callable(getattr(controller,a,None)) for a in names): raise ValueError("Invalid actions")
    return {a:actions[a] for a in names}

def nested_resource_plan(path,controller,*,parent_parameter,name,only=None):
    import re
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}",name): raise ValueError("Invalid route name")
    prefix=nested_resource_prefix(path,parent_parameter)
    return tuple({"action":a,"name":name+"."+a,"path":prefix+suffix,"method":method} for a,(method,suffix) in nested_resource_actions(controller,only=only).items())

def nested_resource_collisions(router,plan):
    from re import sub
    def shape(path): return sub(r"\{[^}:]+(:[^}]+)?\}",lambda m:"{"+(m.group(1) or "")+"}",path)
    existing={(shape(r.path),m) for r in router.routes if hasattr(r,"methods") for m in (r.methods or ())}
    names={r.name for r in router.routes if getattr(r,"name",None)}
    return tuple(row["name"] for row in plan if (shape(row["path"]),row["method"]) in existing or row["name"] in names)

def register_nested_checked(router,path,controller,**options):
    plan=nested_resource_plan(path,controller,**options)
    if nested_resource_collisions(router,plan): raise ValueError("Nested route collision")
    for row in plan: router.add_api_route(row["path"],getattr(controller,row["action"]),methods=[row["method"]],name=row["name"])
    return router

def nested_readonly(router,path,controller,**options):
    return register_nested_checked(router,path,controller,only=["index","show"],**options)

def nested_collection_only(router,path,controller,**options):
    return register_nested_checked(router,path,controller,only=["index","store"],**options)

def nested_resource_names(path,controller,**options):
    return tuple(r["name"] for r in nested_resource_plan(path,controller,**options))

def nested_resource_paths(path,controller,**options):
    return {r["action"]:r["path"] for r in nested_resource_plan(path,controller,**options)}

def nested_resource_require_actions(controller,required):
    if not isinstance(required,(list,tuple)) or not required: raise ValueError("Invalid requirements")
    return tuple(nested_resource_actions(controller,only=required))
