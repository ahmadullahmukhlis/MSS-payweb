from fastapi import Request,HTTPException

def metadata_guard(*,require_header=False,allow_same_site=True,allow_none=True):
    if any(type(v) is not bool for v in (require_header,allow_same_site,allow_none)):raise ValueError("Invalid metadata policy")
    allowed={"same-origin"}
    if allow_same_site:allowed.add("same-site")
    if allow_none:allowed.add("none")
    async def check(request:Request):
        if request.method in ("GET","HEAD","OPTIONS"):return
        sites=request.headers.getlist("sec-fetch-site")
        if not sites and not require_header:return
        if len(sites)!=1 or sites[0] not in allowed:raise HTTPException(403,"Cross-site mutation denied")
    return check

fetch_metadata_guard=metadata_guard()

def validate_sites(sites):
    if not isinstance(sites,(list,tuple)) or not sites or any(s not in ("same-origin","same-site","none") for s in sites):raise ValueError("Invalid fetch site policy")
    return tuple(dict.fromkeys(sites))

def safe_method(method):
    return method in ("GET","HEAD","OPTIONS")

def fetch_site(headers):
    values=[v for k,v in headers if k.lower()==b"sec-fetch-site"]
    if not values:return None
    if len(values)!=1 or values[0] not in (b"same-origin",b"same-site",b"cross-site",b"none"):raise ValueError("Invalid fetch site")
    return values[0].decode()

def fetch_decision(method,headers,*,sites=("same-origin",),require_metadata=True):
    sites=validate_sites(sites)
    if type(require_metadata) is not bool:raise ValueError("Invalid metadata policy")
    if safe_method(method):return {"allowed":True,"reason":"safe_method"}
    try:site=fetch_site(headers)
    except ValueError:return {"allowed":False,"reason":"invalid_metadata"}
    if site is None:return {"allowed":not require_metadata,"reason":"missing_metadata"}
    return {"allowed":site in sites,"reason":"allowed_site" if site in sites else "denied_site"}

def require_fetch(method,headers,**policy):
    decision=fetch_decision(method,headers,**policy)
    if not decision["allowed"]:raise HTTPException(403,"Fetch metadata policy denied",headers={"Cache-Control":"no-store"})
    return decision

def strict_fetch_guard(*,sites=("same-origin",),require_metadata=True):
    sites=validate_sites(sites)
    if type(require_metadata) is not bool:raise ValueError("Invalid metadata policy")
    async def check(request:Request):
        require_fetch(request.method,request.scope.get("headers",[]),sites=sites,require_metadata=require_metadata)
    return check

def fetch_mode(headers):
    values=[v for k,v in headers if k.lower()==b"sec-fetch-mode"]
    if not values:return None
    if len(values)!=1 or values[0] not in (b"cors",b"navigate",b"no-cors",b"same-origin",b"websocket"):raise ValueError("Invalid fetch mode")
    return values[0].decode()

def require_fetch_modes(headers,modes):
    if not isinstance(modes,(list,tuple)) or not modes or any(v not in ("cors","navigate","no-cors","same-origin") for v in modes):raise ValueError("Invalid fetch mode policy")
    try:mode=fetch_mode(headers)
    except ValueError:mode=None
    if mode not in modes:raise HTTPException(403,"Fetch mode denied")
    return mode

def strict_fetch_mode_guard(*,modes=("cors","same-origin"),sites=("same-origin",),require_metadata=True):
    guard=strict_fetch_guard(sites=sites,require_metadata=require_metadata)
    if not isinstance(modes,(list,tuple)) or not modes or any(v not in ("cors","navigate","no-cors","same-origin") for v in modes):raise ValueError("Invalid fetch mode policy")
    modes=tuple(modes)
    async def check(request:Request):
        await guard(request)
        if not safe_method(request.method):require_fetch_modes(request.scope.get("headers",[]),modes)
    return check

def fetch_policy_report(*,sites=("same-origin",),require_metadata=True):
    sites=validate_sites(sites)
    if type(require_metadata) is not bool:raise ValueError("Invalid metadata policy")
    return {"sites":sites,"require_metadata":require_metadata,"exempt_methods":("GET","HEAD","OPTIONS")}
