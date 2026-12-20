from urllib.parse import urlsplit
import ipaddress
def validate_origins(origins,*,allow_localhost=False):
    if isinstance(origins,str):raise TypeError("Expected origin collection")
    result=[]
    for origin in origins:
        if not isinstance(origin,str) or not origin or any(c.isspace() or ord(c)<32 for c in origin) or "\\" in origin:raise ValueError("Invalid origin")
        parsed=urlsplit(origin)
        host=parsed.hostname
        if not host or parsed.username is not None or parsed.password is not None or parsed.path or parsed.query or parsed.fragment or "*" in origin:raise ValueError("Explicit origin required")
        local=host=="localhost"
        try:local=local or ipaddress.ip_address(host).is_loopback
        except ValueError:pass
        if parsed.scheme!="https" and not (allow_localhost and local and parsed.scheme=="http"):raise ValueError("HTTPS origin required")
        port=parsed.port
        default=443 if parsed.scheme=="https" else 80
        authority="["+host+"]" if ":" in host else host
        canonical=parsed.scheme+"://"+authority+(":"+str(port) if port and port!=default else "")
        if canonical!=origin:raise ValueError("Canonical origin required")
        if canonical not in result:result.append(canonical)
    return tuple(result)

def validate_test_origin(origin):
    return validate_origins([origin],allow_localhost=True)[0]

def validate_preflight_method(method):
    if method not in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS"):raise ValueError("Invalid method")
    return method

def validate_test_headers(names):
    import re
    if not isinstance(names,(list,tuple)) or len(names)>20 or any(not isinstance(n,str) or not re.fullmatch(r"[a-z0-9-]{1,64}",n) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid header selection")
    return tuple(names)

def preflight_headers(origin,method,headers=()):
    result={"Origin":validate_test_origin(origin),"Access-Control-Request-Method":validate_preflight_method(method)}
    headers=validate_test_headers(headers)
    if headers:result["Access-Control-Request-Headers"]=", ".join(headers)
    return result

def cors_observation(response,origin):
    validate_test_origin(origin)
    headers=response.headers;allowed=headers.get("access-control-allow-origin")
    return {"status":response.status_code,"origin_allowed":allowed==origin,"wildcard":allowed=="*","credentials":headers.get("access-control-allow-credentials")=="true","varies_origin":"origin" in {v.strip().lower() for v in headers.get("vary","").split(",")}}

def check_preflight(client,path,origin,method,*,headers=()):
    if not isinstance(path,str) or not path.startswith("/") or path.startswith("//") or "\\" in path or any(ord(c)<32 for c in path):raise ValueError("Invalid local path")
    return cors_observation(client.options(path,headers=preflight_headers(origin,method,headers),follow_redirects=False),origin)

def require_allowed_preflight(result,*,credentials=False):
    if type(credentials) is not bool or not 200<=result["status"]<300 or not result["origin_allowed"] or result["wildcard"] or not result["varies_origin"] or result["credentials"] is not credentials:raise AssertionError("Allowed preflight contract failed")
    return result

def require_denied_preflight(result):
    if result["origin_allowed"] or result["wildcard"]:raise AssertionError("Unexpected origin permission")
    return result

def origin_regression_report(client,path,*,allowed,denied,method="GET",credentials=False):
    allowed=validate_origins(allowed);denied=validate_origins(denied)
    if not allowed or not denied or len(allowed)+len(denied)>50 or set(allowed)&set(denied):raise ValueError("Invalid origin test set")
    passed=[];failed=[]
    for origin in (*allowed,*denied):
        observation=check_preflight(client,path,origin,method)
        try:
            if origin in allowed:require_allowed_preflight(observation,credentials=credentials)
            else:require_denied_preflight(observation)
        except AssertionError:failed.append(origin)
        else:passed.append(origin)
    return {"ready":not failed,"passed":tuple(passed),"failed":tuple(failed)}

def require_origin_regression(client,path,**options):
    report=origin_regression_report(client,path,**options)
    if not report["ready"]:raise AssertionError("CORS deployment contract failed")
    return report
