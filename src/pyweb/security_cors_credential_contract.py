from urllib.parse import urlsplit
def credentialed_origins(origins):
    result=[]
    for value in origins:
        if not isinstance(value,str) or any(c.isspace() for c in value):raise ValueError("Invalid origin")
        p=urlsplit(value)
        if p.scheme not in ("https","http") or not p.hostname or p.username is not None or p.password is not None or p.path or p.query or p.fragment or "*" in value:raise ValueError("Explicit origin required")
        if p.scheme=="http" and p.hostname not in ("localhost","127.0.0.1","::1"):raise ValueError("HTTPS required")
        _=p.port
        if value not in result:result.append(value)
    if not result:raise ValueError("Origin allowlist required")
    return result

def canonical_origin(value):
    import ipaddress,re
    if not isinstance(value,str) or not 1<=len(value)<=2048 or not value.isascii() or any(ord(c)<=32 or ord(c)==127 for c in value) or any(c in value for c in ("\\","%","?","#")):
        raise ValueError("Invalid origin")
    credentialed_origins([value])
    p=urlsplit(value);host=p.hostname
    try:
        address=ipaddress.ip_address(host)
        host=f"[{address.compressed}]" if address.version==6 else str(address)
    except ValueError:
        if len(host)>253 or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",label) for label in host.split(".")):
            raise ValueError("Invalid origin host")
    port=p.port;default=443 if p.scheme=="https" else 80
    if port==0:raise ValueError("Invalid origin port")
    return f"{p.scheme}://{host}"+(f":{port}" if port not in (None,default) else "")

def normalize_origins(origins):
    if not isinstance(origins,(list,tuple)) or not 1<=len(origins)<=100:
        raise ValueError("Invalid allowlist")
    return tuple(dict.fromkeys(canonical_origin(v) for v in origins))

def origin_allowed(origin,origins):
    allowed=normalize_origins(origins)
    try:return canonical_origin(origin) in allowed
    except ValueError:return False

def require_origin(origin,origins):
    if not origin_allowed(origin,origins):raise PermissionError("Origin denied")
    return canonical_origin(origin)

def validate_methods(methods):
    if not isinstance(methods,(tuple,list)) or not 1<=len(methods)<=10 or any(m not in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS") for m in methods):
        raise ValueError("Explicit methods required")
    return tuple(dict.fromkeys(methods))

def validate_headers(headers):
    import re
    if not isinstance(headers,(tuple,list)) or len(headers)>100 or any(not isinstance(h,str) or not re.fullmatch(r"[A-Za-z0-9-]{1,128}",h) for h in headers):
        raise ValueError("Explicit headers required")
    return tuple(dict.fromkeys(h.lower() for h in headers))

def cors_options(origins,*,methods=("GET",),headers=(),max_age=600):
    if type(max_age) is not int or not 0<=max_age<=86400:
        raise ValueError("Invalid preflight cache age")
    return {"allow_origins":list(normalize_origins(origins)),"allow_credentials":True,"allow_methods":list(validate_methods(methods)),"allow_headers":list(validate_headers(headers)),"max_age":max_age}

def install_credentialed_cors(app,origins,**options):
    from starlette.middleware.cors import CORSMiddleware
    app.add_middleware(CORSMiddleware,**cors_options(origins,**options))
    return app

def origin_changes(previous,current):
    a,b=set(normalize_origins(previous)),set(normalize_origins(current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def cors_report(origins,**options):
    policy=cors_options(origins,**options)
    return {"origins":len(policy["allow_origins"]),"methods":tuple(policy["allow_methods"]),"headers":tuple(policy["allow_headers"]),"credentials":True,"max_age":policy["max_age"]}
