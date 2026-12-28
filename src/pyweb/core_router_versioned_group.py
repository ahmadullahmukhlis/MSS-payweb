import re

def include_version(router,child,version,*,prefix="/api",dependencies=None):
    return include_version_checked(router,child,version,prefix=prefix,dependencies=dependencies)

def normalize_api_version(version):
    if type(version) is int: version=f"v{version}"
    if not isinstance(version,str) or not re.fullmatch(r"v[1-9][0-9]{0,3}",version): raise ValueError("Invalid API version")
    return version

def version_prefix(version,prefix='/api'):
    version=normalize_api_version(version)
    if not isinstance(prefix,str) or len(prefix)>1024 or (prefix!="/" and not re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+/?",prefix)):raise ValueError("Invalid API prefix")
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
    root=version_prefix(1,prefix).rsplit("/",1)[0].rstrip("/")+"/"; found=set()
    for route in router.routes:
        path=getattr(route,"path","")
        if path.startswith(root):
            v=path[len(root):].split("/",1)[0]
            if re.fullmatch(r"v[1-9][0-9]{0,3}",v): found.add(v)
    return tuple(sorted(found,key=lambda v:int(v[1:])))

def version_route_diff(router,before,after,*,prefix='/api'):
    available=version_inventory(router,prefix=prefix)
    if normalize_api_version(before) not in available or normalize_api_version(after) not in available:raise ValueError("Unknown API version")
    def keys(version):
        root=version_prefix(version,prefix)
        return {(r["path"][len(root):],m) for r in version_route_catalog(router,version,prefix=prefix) for m in r["methods"]}
    a,b=keys(before),keys(after)
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def require_version_compatible(router,before,after,*,prefix='/api'):
    report=version_route_diff(router,before,after,prefix=prefix)
    if report["removed"]: raise ValueError("API routes removed")
    return report

def _dependencies(dependencies):
    from fastapi.params import Depends
    if dependencies is None:return []
    if not isinstance(dependencies,(list,tuple)) or len(dependencies)>100 or any(not isinstance(d,Depends) for d in dependencies):
        raise ValueError("Invalid version dependencies")
    return list(dependencies)

def _signature(path):
    # Distinct parameter names with the same converter match the same URL shape.
    return re.sub(r"\{[^{}:]+(?::([^{}]+))?\}",lambda m:"{:"+str(m.group(1) or "str")+"}",path)

def _preflight(router,child,root):
    if router is child:raise ValueError("Cannot include router into itself")
    planned=[]
    for route in child.routes:
        if hasattr(route,"methods"):
            path=getattr(route,"path",None)
            if not isinstance(path,str) or len(path)>4096 or not path.startswith("/") and path!="" or any(ord(c)<32 or c in "?#\\" for c in path):
                raise ValueError("Invalid version route")
            planned.extend((_signature(root+path),m) for m in route.methods or ())
    existing={(_signature(r.path),m) for r in router.routes if hasattr(r,"methods") and hasattr(r,"path") for m in r.methods or ()}
    if existing.intersection(planned) or len(set(planned))!=len(planned):raise ValueError("Duplicate versioned route")

def include_version_checked(router,child,version,*,prefix='/api',dependencies=None):
    root=version_prefix(version,prefix);dependencies=_dependencies(dependencies)
    _preflight(router,child,root)
    router.include_router(child,prefix=root,dependencies=dependencies)
    return router

def include_version_set(router,child,versions,*,prefix='/api',dependencies=None):
    if not isinstance(versions,(tuple,list)) or not 1<=len(versions)<=100: raise ValueError("Invalid versions")
    versions=tuple(normalize_api_version(v) for v in versions)
    if len(set(versions))!=len(versions): raise ValueError("Duplicate versions")
    dependencies=_dependencies(dependencies)
    roots=[]
    for v in versions:
        if version_route_catalog(router,v,prefix=prefix):raise ValueError("Version already registered")
        root=version_prefix(v,prefix);_preflight(router,child,root);roots.append(root)
    for root in roots:router.include_router(child,prefix=root,dependencies=dependencies)
    return router

def version_operation_contract(router,version,*,prefix="/api"):
    root=version_prefix(version,prefix)
    result={}
    for row in version_route_catalog(router,version,prefix=prefix):
        for method in row["methods"]:
            key=(row["path"][len(root):],method)
            if key in result:raise ValueError("Ambiguous version operation")
            result[key]=row["name"]
    return result
