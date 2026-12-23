import re
class ContentSecurityPolicy:
    def __init__(self,app,*,directives,report_only=False):
        self.app=app
        parts=[]
        for name,values in directives.items():
            if not re.fullmatch("[a-z][a-z0-9-]*",name):raise ValueError("Invalid directive")
            if isinstance(values,str):raise TypeError("Expected source list")
            values=tuple(values)
            if any(not isinstance(v,str) or not v or any(c.isspace() or c in ";," or ord(c)<33 or ord(c)>126 for c in v) for v in values):raise ValueError("Invalid source")
            parts.append(" ".join((name,*values)))
        if not parts:raise ValueError("Policy required")
        self.value="; ".join(parts).encode("ascii")
        self.header=b"content-security-policy-report-only" if report_only else b"content-security-policy"
    async def __call__(self,scope,receive,send):
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=list(message.get("headers",[]))
                headers.append((self.header,self.value))
                message={**message,"headers":headers}
            await send(message)
        await self.app(scope,receive,wrapped if scope["type"]=="http" else send)

def csp_directives(directives):
    if not isinstance(directives,dict) or not 1<=len(directives)<=100: raise ValueError("Invalid directives")
    result={}
    for name,values in directives.items():
        if not isinstance(name,str) or not re.fullmatch(r"[a-z][a-z0-9-]*",name) or not isinstance(values,(tuple,list)) or len(values)>100 or any(not isinstance(v,str) or not v or len(v)>1024 or any(c.isspace() or c in ";," or ord(c)<33 or ord(c)>126 for c in v) for v in values) or len(set(values))!=len(values): raise ValueError("Invalid directive")
        if "'none'" in values and len(values)!=1: raise ValueError("Invalid none source")
        result[name]=tuple(values)
    return result

def csp_serialize(directives):
    value="; ".join(" ".join((name,*values)) for name,values in csp_directives(directives).items())
    if len(value)>16384: raise ValueError("CSP exceeds budget")
    return value

def csp_parse(value):
    if not isinstance(value,str) or not 1<=len(value)<=16384: raise ValueError("Invalid policy")
    result={}
    for part in value.split(";"):
        tokens=part.strip().split()
        if not tokens: continue
        if tokens[0] in result: raise ValueError("Duplicate directive")
        result[tokens[0]]=tokens[1:]
    return csp_directives(result)

def csp_merge(base,extra):
    a,b=map(csp_directives,(base,extra))
    if a.keys()&b.keys(): raise ValueError("Directive collision")
    return {**a,**b}

def csp_replace(directives,name,values):
    return csp_directives({**csp_directives(directives),name:values})

def csp_require_restrictive(directives):
    rows=csp_directives(directives)
    if rows.get("object-src")!=("'none'",) or rows.get("frame-ancestors")!=("'none'",) or "default-src" not in rows: raise ValueError("Required restrictive directives missing")
    for name in ("default-src","script-src","script-src-elem","script-src-attr"):
        if any(v in ("*","'unsafe-inline'","'unsafe-eval'","data:") for v in rows.get(name,())): raise ValueError("Unsafe script source")
    return rows

def csp_nonce():
    import secrets
    return secrets.token_urlsafe(24)

def csp_with_nonce(directives,nonce,*,name='script-src'):
    if name not in ("script-src","style-src") or not isinstance(nonce,str) or not re.fullmatch(r"[A-Za-z0-9_-]{32,128}",nonce): raise ValueError("Invalid nonce")
    rows=csp_directives(directives);values=tuple(v for v in rows.get(name,()) if v!="'none'")
    return csp_replace(rows,name,(*values,"'nonce-"+nonce+"'"))

def csp_headers(directives,*,report_only=False):
    if type(report_only) is not bool: raise ValueError("Invalid policy")
    return {"Content-Security-Policy-Report-Only" if report_only else "Content-Security-Policy":csp_serialize(directives)}

def strict_csp_middleware(app,directives,*,report_only=False):
    if not callable(app) or type(report_only) is not bool: raise ValueError("Invalid middleware")
    headers=csp_headers(csp_require_restrictive(directives),report_only=report_only)
    key,value=next(iter(headers.items()));key=key.lower().encode("ascii");value=value.encode("ascii")
    async def middleware(scope,receive,send):
        async def wrapped(message):
            if message["type"]=="http.response.start":
                message={**message,"headers":[(k,v) for k,v in message.get("headers",[]) if k.lower()!=key]+[(key,value)]}
            await send(message)
        return await app(scope,receive,wrapped if scope["type"]=="http" else send)
    return middleware
