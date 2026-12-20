from starlette.responses import PlainTextResponse
from urllib.parse import parse_qsl
from itertools import islice
import re
class RejectMethodOverride:
    def __init__(self,app,*,query=False,extra_headers=()):
        if type(query) is not bool or isinstance(extra_headers,(str,bytes)):raise ValueError("Invalid override policy")
        names=tuple(islice(extra_headers,33))
        if len(names)>32 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9-]{1,100}",n) for n in names):raise ValueError("Invalid override header")
        self.app,self.query=app,query
        self.forbidden={b"x-http-method-override",b"x-method-override",b"x-http-method"}|{n.lower().encode() for n in names}
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            blocked=any(key.lower() in self.forbidden for key,value in scope.get("headers",[]))
            if self.query and not blocked:
                raw=scope.get("query_string",b"")
                try:
                    if len(raw)>8192:raise ValueError()
                    blocked=any(k.casefold()=="_method" for k,v in parse_qsl(raw.decode("ascii"),keep_blank_values=True,max_num_fields=256))
                except (ValueError,UnicodeError):blocked=True
            if blocked:return await PlainTextResponse("Method override not supported",status_code=400,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)

def override_headers(headers):
    forbidden={b"x-http-method-override",b"x-method-override",b"x-http-method"}
    return tuple(sorted({k.lower() for k,v in headers if k.lower() in forbidden}))

def validate_query_keys(keys):
    import re
    if not isinstance(keys,(tuple,list)) or not 1<=len(keys)<=16 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",k) for k in keys):
        raise ValueError("Invalid override query keys")
    return tuple(sorted({k.lower() for k in keys}))

def override_query_keys(query,*,keys=("_method",),max_bytes=8192):
    from urllib.parse import parse_qsl
    keys=validate_query_keys(keys)
    if type(max_bytes) is not int or not 1<=max_bytes<=65536 or not isinstance(query,bytes) or len(query)>max_bytes:
        raise ValueError("Invalid query budget")
    import re
    if re.search(rb"%(?![0-9a-fA-F]{2})",query):raise ValueError("Malformed query escape")
    pairs=parse_qsl(query.decode("ascii"),keep_blank_values=True,encoding="utf-8",errors="strict",max_num_fields=1000)
    return tuple(sorted({k.lower() for k,v in pairs if k.lower() in keys}))

def override_report(headers,query,**options):
    names=override_headers(headers);keys=override_query_keys(query,**options)
    return {"headers":names,"query_keys":keys,"accepted":not names and not keys}

def override_status(headers,query,**options):
    try:report=override_report(headers,query,**options)
    except ValueError:return 400
    return None if report["accepted"] else 400

def require_no_override(headers,query,**options):
    from fastapi import HTTPException
    if override_status(headers,query,**options):
        raise HTTPException(400,"Method override not supported",headers={"Cache-Control":"no-store"})
    return True

def override_rejection():
    return PlainTextResponse("Method override not supported",status_code=400,headers={"Cache-Control":"no-store"})

def method_override_dependency(**options):
    override_query_keys(b"",**options)
    async def check(request:OverrideRequest):
        require_no_override(request.scope.get("headers",[]),request.scope.get("query_string",b""),**options)
    return check
from starlette.requests import Request as OverrideRequest

class StrictRejectMethodOverride:
    def __init__(self,app,*,keys=("_method",),max_bytes=8192):
        keys=validate_query_keys(keys);override_query_keys(b"",keys=keys,max_bytes=max_bytes)
        self.app=app;self.options={"keys":keys,"max_bytes":max_bytes}
    async def __call__(self,scope,receive,send):
        if scope.get("type")=="http" and override_status(scope.get("headers",[]),scope.get("query_string",b""),**self.options):
            return await override_rejection()(scope,receive,send)
        return await self.app(scope,receive,send)

def install_override_guard(app,**options):
    override_query_keys(b"",**options)
    app.add_middleware(StrictRejectMethodOverride,**options)
    return app
