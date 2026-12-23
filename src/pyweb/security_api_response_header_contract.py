def assert_security_headers(response,*,require_no_store=False,require_hsts=False):
    headers=response.headers
    if headers.get("x-content-type-options","").lower()!="nosniff":raise AssertionError("Missing nosniff")
    if require_no_store and "no-store" not in {item.strip().lower() for item in headers.get("cache-control","").split(",")}:raise AssertionError("Missing no-store")
    if require_hsts:
        directives={}
        for item in headers.get("strict-transport-security","").split(";"):
            key,sep,value=item.strip().partition("=")
            if key.lower() in directives:raise AssertionError("Duplicate HSTS directive")
            directives[key.lower()]=value.strip()
        age=directives.get("max-age","")
        if not age.isascii() or not age.isdigit() or int(age)<31536000:raise AssertionError("Insufficient HSTS max-age")
    return response

def assert_header_single(response,name):
    values=response.headers.getlist(name)
    if len(values)!=1: raise AssertionError("Expected exactly one header")
    return values[0]

def assert_no_sniff(response):
    if assert_header_single(response,"x-content-type-options").lower()!="nosniff": raise AssertionError("Missing nosniff")
    return response

def assert_frame_denial(response):
    if assert_header_single(response,"x-frame-options").upper()!="DENY": raise AssertionError("Frame denial missing")
    return response

def assert_referrer_policy(response,*,allowed=('no-referrer','same-origin','strict-origin-when-cross-origin')):
    value=assert_header_single(response,"referrer-policy").lower()
    if value not in allowed: raise AssertionError("Unexpected referrer policy")
    return value

def assert_no_store(response):
    directives={p.strip().lower() for p in assert_header_single(response,"cache-control").split(",")}
    if "no-store" not in directives: raise AssertionError("Missing no-store")
    return response

def assert_no_server_details(response):
    if any(k in response.headers for k in ("x-powered-by","x-aspnet-version","x-runtime")): raise AssertionError("Server details exposed")
    return response

def assert_csp_present(response,*,report_only=False):
    if type(report_only) is not bool: raise ValueError("Invalid policy")
    name="content-security-policy-report-only" if report_only else "content-security-policy"
    value=assert_header_single(response,name)
    if not value.strip(): raise AssertionError("Empty CSP")
    return value

def assert_permissions_denied(response,features):
    if not isinstance(features,(list,tuple)) or not features: raise ValueError("Invalid features")
    import re
    value=assert_header_single(response,"permissions-policy")
    for feature in features:
        if not isinstance(feature,str) or not re.fullmatch(r"[a-z][a-z-]*",feature): raise ValueError("Invalid feature")
        if not re.search(r"(?:^|,)\s*"+re.escape(feature)+r"\s*=\s*\(\s*\)\s*(?:,|$)",value): raise AssertionError("Feature not denied")
    return response

def assert_cookie_attributes(response,name,*,secure=True,http_only=True,same_site='lax'):
    from http.cookies import SimpleCookie
    if type(secure) is not bool or type(http_only) is not bool or same_site not in ("lax","strict","none"): raise ValueError("Invalid cookie policy")
    matches=[]
    for value in response.headers.getlist("set-cookie"):
        cookie=SimpleCookie();cookie.load(value)
        if name in cookie: matches.append(cookie[name])
    if len(matches)!=1: raise AssertionError("Cookie missing or duplicated")
    c=matches[0]
    if (secure and not c["secure"]) or (http_only and not c["httponly"]) or c["samesite"].lower()!=same_site: raise AssertionError("Cookie security attributes missing")
    return response

def assert_protected_response(response,*,hsts=False):
    assert_security_headers(response,require_no_store=True,require_hsts=hsts)
    assert_no_sniff(response);assert_no_store(response);assert_no_server_details(response)
    return response
