import re

def include_version(router,child,version,*,prefix="/api",dependencies=None):
    if not isinstance(version,str) or not re.fullmatch(r"v[1-9][0-9]{0,3}",version):raise ValueError("Invalid API version")
    if not isinstance(prefix,str) or not prefix.startswith("/") or "{" in prefix or "}" in prefix:raise ValueError("Invalid prefix")
    router.include_router(child,prefix=prefix.rstrip("/")+"/"+version,dependencies=dependencies or [])
    return router

def normalize_api_version(version):
    if type(version) is int: version=f"v{version}"
    if not isinstance(version,str) or not re.fullmatch(r"v[1-9][0-9]{0,3}",version): raise ValueError("Invalid API version")
    return version

def version_prefix(version,prefix='/api'):
    version=normalize_api_version(version)
    if not isinstance(prefix,str) or not re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+/?",prefix): raise ValueError("Invalid API prefix")
    return prefix.rstrip("/")+"/"+version

def version_path(version,path,*,prefix='/api'):
    if not isinstance(path,str) or not path.startswith("/") or path.startswith("//") or any(c in path for c in ("?","#","\\","\r","\n")): raise ValueError("Invalid route path")
    return version_prefix(version,prefix)+path

def version_route_catalog(router,version,*,prefix='/api'):
    root=version_prefix(version,prefix)
    return tuple({"name":r.name,"path":r.path,"methods":tuple(sorted(r.methods or ()))} for r in router.routes if hasattr(r,"methods") and (r.path==root or r.path.startswith(root+"/")))

def version_route_names(router,version,*,prefix='/api'):
    return tuple(r["name"] for r in version_route_catalog(router,version,prefix=prefix))

def version_inventory(router,*,prefix='/api'):
    root=version_prefix(1,prefix).rsplit("/",1)[0]+"/"; found=set()
    for route in router.routes:
        path=getattr(route,"path","")
        if path.startswith(root):
            v=path[len(root):].split("/",1)[0]
            if re.fullmatch(r"v[1-9][0-9]{0,3}",v): found.add(v)
    return tuple(sorted(found,key=lambda v:int(v[1:])))

def version_route_diff(router,before,after,*,prefix='/api'):
    def keys(version):
        root=version_prefix(version,prefix)
        return {(r["path"][len(root):],m) for r in version_route_catalog(router,version,prefix=prefix) for m in r["methods"]}
    a,b=keys(before),keys(after)
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def require_version_compatible(router,before,after,*,prefix='/api'):
    report=version_route_diff(router,before,after,prefix=prefix)
    if report["removed"]: raise ValueError("API routes removed")
    return report

def include_version_checked(router,child,version,*,prefix='/api',dependencies=None):
    root=version_prefix(version,prefix)
    existing={(r["path"],m) for r in version_route_catalog(router,version,prefix=prefix) for m in r["methods"]}
    planned=[]
    for route in child.routes:
        if hasattr(route,"methods"): planned.extend((root+route.path,m) for m in route.methods or ())
    if existing.intersection(planned) or len(set(planned))!=len(planned): raise ValueError("Duplicate versioned route")
    router.include_router(child,prefix=root,dependencies=dependencies or [])
    return router

def include_version_set(router,child,versions,*,prefix='/api',dependencies=None):
    if not isinstance(versions,(tuple,list)) or not 1<=len(versions)<=100: raise ValueError("Invalid versions")
    versions=tuple(normalize_api_version(v) for v in versions)
    if len(set(versions))!=len(versions): raise ValueError("Duplicate versions")
    for v in versions:
        if version_route_catalog(router,v,prefix=prefix): raise ValueError("Version already registered")
    for v in versions: include_version_checked(router,child,v,prefix=prefix,dependencies=dependencies)
    return router
