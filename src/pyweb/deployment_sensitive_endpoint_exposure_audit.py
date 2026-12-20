from fastapi.routing import APIRoute
def exposed_management_routes(app,*,paths=("/docs","/redoc","/openapi.json"),allowed=()):
    targets=set(paths)-set(allowed)
    return sorted({route.path for route in app.routes if getattr(route,"path",None) in targets})
def require_hidden_management_routes(app,**options):
    if exposed_management_routes(app,**options):raise RuntimeError("Management endpoints remain registered")

def validate_management_paths(paths):
    if not isinstance(paths,(tuple,list)) or not 1<=len(paths)<=100 or len(set(paths))!=len(paths) or any(not isinstance(p,str) or not p.startswith("/") or p.startswith("//") or any(c in p for c in ("?","#","{","}","\\")) or any(c.isspace() for c in p) for p in paths):raise ValueError("Invalid management paths")
    return tuple(paths)

def mounted_routes(app,*,max_routes=10000,max_depth=16):
    from starlette.routing import Mount
    if type(max_routes) is not int or not 1<=max_routes<=10000 or type(max_depth) is not int or not 1<=max_depth<=32:raise ValueError("Invalid route budget")
    rows=[];visited=0
    def walk(routes,prefix,depth):
        nonlocal visited
        if depth>max_depth:raise ValueError("Mount depth exceeded")
        for route in routes:
            visited+=1
            if visited>max_routes:raise ValueError("Route budget exceeded")
            path=prefix+getattr(route,"path","")
            if isinstance(route,Mount) and route.routes:walk(route.routes,path.rstrip("/"),depth+1)
            else:rows.append({"path":path,"methods":tuple(sorted(getattr(route,"methods",None) or ())),"mount":isinstance(route,Mount)})
    walk(app.routes,"",0)
    return tuple(rows)

def management_matches(app,*,paths=("/docs","/redoc","/openapi.json")):
    paths=validate_management_paths(paths)
    return tuple(r for r in mounted_routes(app) if any(r["path"]==p or r["path"].endswith(p) for p in paths))

def validate_allowed(allowed):
    if allowed==() or allowed==[]:return ()
    return validate_management_paths(allowed)

def management_report(app,*,paths=("/docs","/redoc","/openapi.json"),allowed=()):
    allowed=set(validate_allowed(allowed));rows=management_matches(app,paths=paths)
    exposed=tuple(sorted({r["path"] for r in rows if r["path"] not in allowed}))
    return {"registered":tuple(sorted({r["path"] for r in rows})),"unapproved":exposed,"ready":not exposed}

def require_management_policy(app,**options):
    report=management_report(app,**options)
    if not report["ready"]:raise RuntimeError("Unapproved management routes")
    return report

def opaque_mounts(app):
    return tuple(sorted({r["path"] for r in mounted_routes(app) if r["mount"]}))

def require_auditable_mounts(app,*,allowed=()):
    allowed=set(validate_allowed(allowed))
    if set(opaque_mounts(app))-allowed:raise RuntimeError("Opaque mounts require explicit review")
    return True

def exposure_changes(previous,current,**options):
    a,b=(set(management_report(x,**options)["unapproved"]) for x in (previous,current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

from .core import ServiceProvider
class ManagementExposureGuard(ServiceProvider):
    def __init__(self,*,paths=("/docs","/redoc","/openapi.json"),allowed=(),opaque_allowed=()):
        self.paths=validate_management_paths(paths);self.allowed=validate_allowed(allowed);self.opaque_allowed=validate_allowed(opaque_allowed)
    def boot(self,app):
        require_management_policy(app,paths=self.paths,allowed=self.allowed)
        require_auditable_mounts(app,allowed=self.opaque_allowed)
