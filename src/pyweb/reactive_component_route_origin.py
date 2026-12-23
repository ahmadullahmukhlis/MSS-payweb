from fastapi import Depends,Request,HTTPException
from urllib.parse import urlsplit
def protected_router(components,current_user,*,origin):
    p=urlsplit(origin)
    if p.scheme!="https" or not p.hostname or p.path or p.query or p.fragment or p.username is not None or p.password is not None:raise ValueError("HTTPS origin required")
    async def verify(request:Request):
        if request.method not in ("GET","HEAD","OPTIONS") and request.headers.getlist("origin")!=[origin]:raise HTTPException(403,"Origin denied")
    from fastapi import APIRouter
    router=APIRouter(dependencies=[Depends(verify)])
    router.include_router(components.router(current_user))
    return router

def canonical_origin(value):
    import re
    if not isinstance(value,str) or not 1<=len(value)<=512 or any(ord(c)<33 or ord(c)>126 for c in value): raise ValueError("Invalid origin")
    p=urlsplit(value)
    if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None or p.path or p.query or p.fragment or not re.fullmatch(r"(?:[A-Za-z0-9.-]+|\[[0-9A-Fa-f:]+\])(?::[0-9]+)?",p.netloc): raise ValueError("HTTPS origin required")
    host=p.hostname.lower()
    if ":" in host:
        from ipaddress import IPv6Address
        host="["+str(IPv6Address(host))+"]"
    else:
        if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",part) for part in host.split(".")): raise ValueError("Invalid hostname")
    port=p.port
    if port is not None and not 1<=port<=65535: raise ValueError("Invalid port")
    return "https://"+host+(":"+str(port) if port not in (None,443) else "")

def origin_allowlist(values):
    if not isinstance(values,(tuple,list)) or not 1<=len(values)<=100: raise ValueError("Invalid origin list")
    rows=tuple(canonical_origin(v) for v in values)
    if len(set(rows))!=len(rows): raise ValueError("Duplicate origin")
    return frozenset(rows)

def origin_header(scope):
    values=[v for k,v in scope.get("headers",[]) if k.lower()==b"origin"]
    if not values: return None
    if len(values)!=1 or not isinstance(values[0],bytes): raise ValueError("Ambiguous origin")
    return canonical_origin(values[0].decode("ascii"))

def origin_admitted(method,scope,allowed):
    allowed=origin_allowlist(allowed)
    if method in ("GET","HEAD","OPTIONS"): return True
    try: return origin_header(scope) in allowed
    except (ValueError,UnicodeError): return False

def origin_require(method,scope,allowed):
    if not origin_admitted(method,scope,allowed): raise HTTPException(403,"Origin denied")
    return True

def origin_dependency(allowed):
    rows=tuple(origin_allowlist(allowed))
    async def verify(request:Request): return origin_require(request.method,request.scope,rows)
    return verify

def protected_router_origins(components,current_user,*,origins):
    from fastapi import APIRouter
    router=APIRouter(dependencies=[Depends(origin_dependency(origins))])
    router.include_router(components.router(current_user))
    return router

def origin_policy_report(method,scope,allowed):
    return {"method":method,"required":method not in ("GET","HEAD","OPTIONS"),"admitted":origin_admitted(method,scope,allowed)}

def origin_policy_intersection(left,right):
    rows=origin_allowlist(left)&origin_allowlist(right)
    if not rows: raise ValueError("No shared allowed origins")
    return tuple(sorted(rows))

def origin_policy_difference(before,after):
    a,b=map(origin_allowlist,(before,after))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}
