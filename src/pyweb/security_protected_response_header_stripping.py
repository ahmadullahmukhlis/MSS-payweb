from itertools import islice
import re

class ServerHeaderPolicy:
    def __init__(self,app,*,headers=("server","x-powered-by","x-aspnet-version")):
        if isinstance(headers,(str,bytes)):raise ValueError("Invalid header inventory")
        names=tuple(islice(headers,129))
        if len(names)>128 or any(not isinstance(name,str) or not re.fullmatch(r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]{1,256}",name) for name in names):raise ValueError("Invalid header name")
        self.app,self.names=app,{name.lower().encode() for name in names}
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        async def wrapped(message):
            if message["type"]=="http.response.start":
                message={**message,"headers":[(key,value) for key,value in message.get("headers",[]) if key.lower() not in self.names]}
            await send(message)
        await self.app(scope,receive,wrapped)

def validate_header_names(names):
    import re
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9-]{1,128}",n) for n in names):
        raise ValueError("Invalid header names")
    return tuple(sorted({n.lower() for n in names}))

def disclosure_names():
    return ("server","x-aspnet-version","x-powered-by","x-runtime","x-framework")

def present_headers(headers,names):
    names={n.encode() for n in validate_header_names(names)}
    return tuple(sorted({k.lower().decode("ascii") for k,v in headers if k.lower() in names}))

def strip_headers(headers,names):
    names={n.encode() for n in validate_header_names(names)}
    return [(k,v) for k,v in headers if k.lower() not in names]

def header_strip_report(headers,names):
    headers=list(headers)
    remaining=strip_headers(headers,names)
    return {"removed":len(headers)-len(remaining),"names":present_headers(headers,names),"remaining_count":len(remaining)}

def require_absent(headers,names):
    if present_headers(headers,names):raise AssertionError("Protected response header present")
    return True

def rewrite_header_start(message,names):
    if message.get("type")!="http.response.start":return message
    return {**message,"headers":strip_headers(message.get("headers",[]),names)}

def validate_disclosure_policy(names):
    names=validate_header_names(names)
    if not set(names)<=set(disclosure_names()):raise ValueError("Only disclosure headers may be stripped by strict policy")
    return names

class StrictServerHeaderPolicy(ServerHeaderPolicy):
    def __init__(self,app,*,headers=None):
        super().__init__(app,headers=validate_disclosure_policy(disclosure_names() if headers is None else headers))

def install_disclosure_policy(app,*,headers=None):
    headers=validate_disclosure_policy(disclosure_names() if headers is None else headers)
    app.add_middleware(StrictServerHeaderPolicy,headers=headers)
    return app
