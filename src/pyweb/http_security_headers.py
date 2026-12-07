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
