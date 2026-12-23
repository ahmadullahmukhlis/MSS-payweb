import re
def _token(v):
    if not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_-]+",v):raise ValueError("Invalid token")
    return v
def nosniff():return {"X-Content-Type-Options":"nosniff"}
def frame_options(mode="DENY"):
    if mode not in ("DENY","SAMEORIGIN"):raise ValueError("Invalid mode")
    return {"X-Frame-Options":mode}
def referrer_policy(mode="no-referrer"):
    if mode not in ("no-referrer","same-origin","strict-origin","strict-origin-when-cross-origin"):raise ValueError("Invalid policy")
    return {"Referrer-Policy":mode}
def hsts(seconds,subdomains=False):
    if type(seconds) is not int or seconds<0:raise ValueError("Invalid duration")
    return {"Strict-Transport-Security":f"max-age={seconds}"+("; includeSubDomains" if subdomains else "")}
def cross_origin_opener(mode="same-origin"):
    if mode not in ("same-origin","same-origin-allow-popups","unsafe-none"):raise ValueError("Invalid mode")
    return {"Cross-Origin-Opener-Policy":mode}
def cross_origin_resource(mode="same-origin"):
    if mode not in ("same-origin","same-site","cross-origin"):raise ValueError("Invalid mode")
    return {"Cross-Origin-Resource-Policy":mode}
def cross_origin_embedder(mode="require-corp"):
    if mode not in ("require-corp","credentialless","unsafe-none"):raise ValueError("Invalid mode")
    return {"Cross-Origin-Embedder-Policy":mode}
def permissions_deny(*features):return {"Permissions-Policy":", ".join(_token(f)+"=()" for f in dict.fromkeys(features))}
def csp(directives,report_only=False):
    parts=[]
    for name,values in directives.items():
        _token(name)
        if isinstance(values,str):raise ValueError("Expected source sequence")
        if any(not isinstance(v,str) or any(c in v for c in ";,\r\n") or any(c.isspace() for c in v) for v in values):raise ValueError("Invalid source")
        parts.append(" ".join([name,*values]))
    return {"Content-Security-Policy"+("-Report-Only" if report_only else ""):"; ".join(parts)}
def no_index():return {"X-Robots-Tag":"noindex, nofollow"}
def no_download_cache():return {"Cache-Control":"no-store","Pragma":"no-cache"}
def merge_headers(*policies):
    result={}
    for policy in policies:
        for key,value in policy.items():
            if any(k.lower()==key.lower() for k in result):raise ValueError("Duplicate header")
            result[key]=value
    return result

def header_profile(*,https=False,private=False):
    if type(https) is not bool or type(private) is not bool: raise ValueError("Invalid profile")
    policies=[nosniff(),frame_options(),referrer_policy(),permissions_deny("camera","microphone","geolocation")]
    if https: policies.append(hsts(31536000))
    if private: policies.append(no_download_cache())
    return merge_headers(*policies)

def header_policy_validate(policy):
    if not isinstance(policy,dict) or not 1<=len(policy)<=100: raise ValueError("Invalid policy")
    result={}
    for k,v in policy.items():
        if not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9-]{1,128}",k) or not isinstance(v,str) or not 1<=len(v)<=16384 or any(ord(c)<32 or ord(c)>126 for c in v) or k.lower() in result: raise ValueError("Invalid header")
        if k.lower() in ("set-cookie","content-length","transfer-encoding","connection"): raise ValueError("Unsupported header")
        result[k.lower()]=v
    return result

def header_policy_overlay(base,extra):
    return {**header_policy_validate(base),**header_policy_validate(extra)}

def header_policy_missing(headers,policy):
    expected=header_policy_validate(policy)
    return tuple(k for k,v in expected.items() if headers.get(k)!=v)

def header_policy_require(headers,policy):
    if header_policy_missing(headers,policy): raise AssertionError("Missing or mismatched security headers")
    return True

def header_policy_apply(response,policy):
    response.headers.update(header_policy_validate(policy))
    return response

def header_policy_asgi(headers,policy):
    expected={k.encode("ascii"):v.encode("ascii") for k,v in header_policy_validate(policy).items()}
    return [(k,v) for k,v in headers if k.lower() not in expected]+list(expected.items())

def header_policy_middleware(app,policy):
    if not callable(app): raise TypeError("Expected ASGI app")
    policy=header_policy_validate(policy)
    async def middleware(scope,receive,send):
        async def wrapped(message):
            if message.get("type")=="http.response.start": message={**message,"headers":header_policy_asgi(message.get("headers",[]),policy)}
            await send(message)
        return await app(scope,receive,wrapped if scope.get("type")=="http" else send)
    return middleware

def header_policy_report(headers,policy):
    missing=header_policy_missing(headers,policy)
    return {"ready":not missing,"missing":missing,"expected":tuple(header_policy_validate(policy))}

def header_policy_diff(before,after):
    a,b=map(header_policy_validate,(before,after))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}
