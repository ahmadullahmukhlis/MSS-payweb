from fastapi.routing import APIRoute
from starlette.routing import Mount
from itertools import islice

def unprotected_routes(app,*,authentication,public=(),include_mounts=False):
    if isinstance(authentication,(str,bytes)) or isinstance(public,(str,bytes)) or type(include_mounts) is not bool:raise ValueError("Invalid audit policy")
    accepted=tuple(islice(authentication,101))
    entries=tuple(islice(public,1001))
    if not 1<=len(accepted)<=100 or any(not callable(c) for c in accepted) or len(entries)>1000 or any(not isinstance(e,(tuple,list)) or len(e)!=2 or any(not isinstance(v,str) or not v for v in e) for e in entries):raise ValueError("Invalid audit inventory")
    exempt={tuple(e) for e in entries}
    def covered(root):
        stack=list(root.dependencies)
        seen=set()
        while stack:
            child=stack.pop()
            if id(child) in seen:continue
            seen.add(id(child))
            if any(child.call is check for check in accepted):return True
            if len(seen)>10000:raise ValueError("Dependency inventory exceeds budget")
            stack.extend(child.dependencies)
        return False
    missing=[]
    def walk(routes,prefix="",ancestors=frozenset(),depth=0):
        if depth>32:raise ValueError("Mount depth exceeds budget")
        for route in routes:
            if isinstance(route,APIRoute):
                path=prefix+route.path
                if not covered(route.dependant):
                    missing.extend((method,path) for method in route.methods or () if (method,path) not in exempt)
            elif include_mounts and isinstance(route,Mount) and id(route) not in ancestors:
                walk(route.routes,prefix+route.path,ancestors|{id(route)},depth+1)
    walk(app.routes)
    return sorted(missing)
