from .core import Router
from collections.abc import Mapping

def nested_resource(router:Router,path,controller,*,parent_parameter,name,only=None,dependencies=None,action_dependencies=None):
    return register_nested_checked(router,path,controller,parent_parameter=parent_parameter,name=name,only=only,dependencies=dependencies,action_dependencies=action_dependencies)

def nested_resource_prefix(path,parent_parameter):
    import re
    if not isinstance(path,str) or len(path)>1024 or not re.fullmatch(r"/[A-Za-z0-9_-]+/[A-Za-z0-9_-]+/?",path) or not isinstance(parent_parameter,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*",parent_parameter) or len(parent_parameter)>128 or parent_parameter=="id": raise ValueError("Invalid nested resource")
    a,b=path.strip("/").split("/")
    return "/"+a+"/{"+parent_parameter+"}/"+b

def nested_resource_actions(controller,*,only=None):
    actions={"index":("GET",""),"store":("POST",""),"show":("GET","/{id}"),"update":("PUT","/{id}"),"destroy":("DELETE","/{id}"),"partial_update":("PATCH","/{id}")}
    if only is not None and not isinstance(only,(list,tuple)): raise ValueError("Invalid action selection")
    names=tuple(a for a in actions if a!="partial_update" or callable(getattr(controller,a,None))) if only is None else tuple(only)
    if not 1<=len(names)<=len(actions) or any(not isinstance(a,str) or a not in actions or not callable(getattr(controller,a,None)) for a in names) or len(set(names))!=len(names):raise ValueError("Invalid actions")
    return {a:actions[a] for a in names}

def nested_resource_plan(path,controller,*,parent_parameter,name,only=None):
    import re
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]{0,127}",name): raise ValueError("Invalid route name")
    prefix=nested_resource_prefix(path,parent_parameter)
    return tuple({"action":a,"name":name+"."+a,"path":prefix+suffix,"method":method} for a,(method,suffix) in nested_resource_actions(controller,only=only).items())

def nested_resource_collisions(router,plan):
    from re import sub
    def shape(path):return sub(r"\{[^}:]+(?::([^}]+))?\}",lambda m:"{:"+(m.group(1) or "str")+"}",path)
    from .core_router_versioned_group import _http_route_inventory
    rows=tuple(_http_route_inventory(router))
    existing={(shape(r["path"]),m) for r in rows for m in r["methods"]}
    names={r["name"] for r in rows if r["name"]}
    prefix=getattr(router,"prefix","")
    return tuple(row["name"] for row in plan if (shape(prefix+row["path"]),row["method"]) in existing or row["name"] in names)

def _dependencies(values):
    from fastapi.params import Depends
    if values is None:return ()
    if not isinstance(values,(list,tuple)) or len(values)>100 or any(not isinstance(v,Depends) for v in values):raise ValueError("Invalid nested resource dependencies")
    return tuple(values)

def register_nested_checked(router,path,controller,*,dependencies=None,action_dependencies=None,**options):
    plan=nested_resource_plan(path,controller,**options)
    if nested_resource_collisions(router,plan):raise ValueError("Nested route collision")
    common=_dependencies(dependencies)
    action_dependencies={} if action_dependencies is None else action_dependencies
    if not isinstance(action_dependencies,Mapping) or not set(action_dependencies)<={r["action"] for r in plan}:raise ValueError("Unknown action dependencies")
    selected={k:_dependencies(v) for k,v in action_dependencies.items()}
    handlers=tuple(getattr(controller,row["action"]) for row in plan)
    original=list(router.routes)
    try:
        for row,handler in zip(plan,handlers):
            router.add_api_route(row["path"],handler,methods=[row["method"]],name=row["name"],dependencies=[*common,*selected.get(row["action"],())])
    except Exception:
        router.routes[:]=original
        raise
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
