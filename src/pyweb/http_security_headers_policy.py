class SecurityHeaders:
    def __init__(self,app,*,hsts=False,csp=None):
        if csp is not None and (not isinstance(csp,str) or not csp or any(ord(c)<32 or ord(c)>126 for c in csp)):raise ValueError("Invalid CSP")
        self.app=app
        self.headers={b"x-content-type-options":b"nosniff",b"referrer-policy":b"strict-origin-when-cross-origin",b"x-frame-options":b"DENY"}
        if hsts:self.headers[b"strict-transport-security"]=b"max-age=31536000"
        if csp:self.headers[b"content-security-policy"]=csp.encode("ascii")
    async def __call__(self,scope,receive,send):
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower() not in self.headers]
                message={**message,"headers":headers+list(self.headers.items())}
            await send(message)
        await self.app(scope,receive,wrapped if scope["type"]=="http" else send)

def validate_header_value(value):
    if not isinstance(value,str) or not value or len(value)>8192 or any(not 32<=ord(c)<=126 for c in value):raise ValueError("Invalid header value")
    return value

def hsts_value(max_age=31536000,*,include_subdomains=False,preload=False):
    if type(max_age) is not int or not 0<=max_age<=63072000 or type(include_subdomains) is not bool or type(preload) is not bool:raise ValueError("Invalid HSTS policy")
    if preload and (not include_subdomains or max_age<31536000):raise ValueError("Invalid preload policy")
    return str("max-age="+str(max_age))+("; includeSubDomains" if include_subdomains else "")+("; preload" if preload else "")

def csp_value(directives):
    import re
    if not isinstance(directives,dict) or not 1<=len(directives)<=50:raise ValueError("Invalid CSP directives")
    result=[]
    for name,values in directives.items():
        if not isinstance(name,str) or not re.fullmatch("[a-z][a-z0-9-]*",name) or not isinstance(values,(list,tuple)) or len(values)>100:raise ValueError("Invalid CSP directive")
        tokens=[]
        for token in values:
            validate_header_value(token)
            if any(c.isspace() or c in ";," for c in token):raise ValueError("Invalid CSP token")
            tokens.append(token)
        if "'none'" in tokens and len(tokens)!=1:raise ValueError("Invalid none source")
        result.append(" ".join([name,*tokens]))
    return validate_header_value("; ".join(result))

def referrer_value(value):
    if value not in ("no-referrer","same-origin","strict-origin","strict-origin-when-cross-origin"):raise ValueError("Unsupported referrer policy")
    return value

def frame_value(value):
    if value not in ("DENY","SAMEORIGIN"):raise ValueError("Invalid frame policy")
    return value

def build_headers(*,csp=None,hsts=None,referrer="strict-origin-when-cross-origin",frame="DENY"):
    headers={b"x-content-type-options":b"nosniff",b"referrer-policy":referrer_value(referrer).encode("ascii"),b"x-frame-options":frame_value(frame).encode("ascii")}
    if csp is not None:headers[b"content-security-policy"]=csp_value(csp).encode("ascii")
    if hsts is not None:headers[b"strict-transport-security"]=hsts_value(**hsts).encode("ascii")
    return headers

def merge_security_headers(headers,policy):
    return [(k,v) for k,v in headers if k.lower() not in policy]+list(policy.items())

def header_mismatches(headers,policy):
    return {key:{"expected":value,"actual":tuple(v for k,v in headers if k.lower()==key)} for key,value in policy.items() if tuple(v for k,v in headers if k.lower()==key)!=(value,)}

def require_headers(headers,policy):
    if header_mismatches(headers,policy):raise ValueError("Security header mismatch")
    return headers

class ConfiguredSecurityHeaders(SecurityHeaders):
    def __init__(self,app,**policy):
        self.app=app
        self.headers=build_headers(**policy)

