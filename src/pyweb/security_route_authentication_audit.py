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

def authentication_inventory(app,*,include_mounts=False):
    if type(include_mounts) is not bool: raise ValueError("Invalid policy")
    result=[]
    def walk(routes,prefix="",ancestors=frozenset()):
        if len(ancestors)>32: raise ValueError("Mount depth exceeded")
        for route in routes:
            if isinstance(route,APIRoute):
                for method in sorted(route.methods or ()):
                    if len(result)>=10000: raise ValueError("Route inventory exceeded")
                    result.append((method,prefix+route.path))
            elif include_mounts and isinstance(route,Mount) and id(route) not in ancestors: walk(route.routes,prefix+route.path,ancestors|{id(route)})
    walk(app.routes)
    return tuple(result)

def authentication_report(app,*,authentication,public=(),include_mounts=False):
    rows=authentication_inventory(app,include_mounts=include_mounts)
    public=tuple(islice(public,1001))
    if len(public)>1000 or any(not isinstance(e,(tuple,list)) or len(e)!=2 for e in public): raise ValueError("Invalid public inventory")
    exempt={tuple(e) for e in public}
    missing=tuple(unprotected_routes(app,authentication=authentication,public=public,include_mounts=include_mounts))
    return {"routes":len(rows),"missing":missing,"public":tuple(sorted(exempt&set(rows))),"stale_public":tuple(sorted(exempt-set(rows))),"ready":not missing}

def require_route_authentication(app,**policy):
    report=authentication_report(app,**policy)
    if not report["ready"]: raise RuntimeError("Unauthenticated route inventory")
    return report

def authentication_public_stale(app,public,*,include_mounts=False):
    rows=set(authentication_inventory(app,include_mounts=include_mounts))
    public=tuple(islice(public,1001))
    if len(public)>1000 or any(not isinstance(v,(list,tuple)) or len(v)!=2 or any(not isinstance(x,str) for x in v) for v in public): raise ValueError("Invalid public inventory")
    return tuple(sorted({tuple(v) for v in public}-rows))

def require_exact_public_routes(app,public,*,include_mounts=False):
    stale=authentication_public_stale(app,public,include_mounts=include_mounts)
    if stale: raise ValueError("Stale public route entries")
    return True

def authentication_missing_by_method(app,**policy):
    from collections import Counter
    return dict(Counter(m for m,p in unprotected_routes(app,**policy)))

def authentication_missing_under(app,prefix,**policy):
    if not isinstance(prefix,str) or not prefix.startswith("/"): raise ValueError("Invalid prefix")
    prefix=prefix.rstrip("/")
    return tuple((m,p) for m,p in unprotected_routes(app,**policy) if p==prefix or p.startswith(prefix+"/"))

def authentication_changes(before,after):
    a,b=set(before["missing"]),set(after["missing"])
    return {"new":tuple(sorted(b-a)),"resolved":tuple(sorted(a-b))}

def authentication_require_regression_free(before,after):
    report=authentication_changes(before,after)
    if report["new"]: raise RuntimeError("New unauthenticated routes")
    return report

def authentication_audit_gate(app,**policy):
    report=require_route_authentication(app,**policy)
    if report["stale_public"]: raise ValueError("Stale public route policy")
    return report
