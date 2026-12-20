from starlette.responses import PlainTextResponse
class IdentityEncodingOnly:
    def __init__(self,app,*,require_explicit=False):
        if type(require_explicit) is not bool:raise ValueError("Invalid encoding policy")
        self.app,self.require_explicit=app,require_explicit
    async def __call__(self,scope,receive,send):
        if scope["type"]=="http":
            values=[v for k,v in scope.get("headers",[]) if k.lower()==b"content-encoding"]
            invalid=any(len(v)>128 or any(c<32 and c!=9 or c==127 for c in v) for v in values)
            normalized=[v.strip(b" "+bytes([9])).lower() for v in values]
            if invalid or (not values and self.require_explicit) or (values and normalized!=[b"identity"]):
                return await PlainTextResponse("Unsupported content encoding",status_code=415,headers={"Cache-Control":"no-store"})(scope,receive,send)
        await self.app(scope,receive,send)

def encoding_values(headers):
    return tuple(v for k,v in headers if k.lower()==b"content-encoding")

def parse_encoding(value):
    import re
    if not isinstance(value,bytes) or not 1<=len(value)<=128:
        raise ValueError("Invalid encoding")
    value=value.strip(b" ").lower()
    if not re.fullmatch(rb"[a-z0-9][a-z0-9_-]*",value):
        raise ValueError("Invalid encoding")
    return value.decode("ascii")

def unique_encoding(headers):
    values=encoding_values(headers)
    if not values:return None
    if len(values)!=1:raise ValueError("Ambiguous encoding")
    return parse_encoding(values[0])

def identity_status(headers):
    try:encoding=unique_encoding(headers)
    except ValueError:return 400
    return None if encoding in (None,"identity") else 415

def identity_report(headers):
    headers=tuple(headers);status=identity_status(headers)
    return {"accepted":status is None,"status":status,"explicit":bool(encoding_values(headers))}

def encoding_rejection(status):
    if status not in (400,415):raise ValueError("Invalid status")
    return PlainTextResponse("Invalid or unsupported content encoding",status_code=status,headers={"Cache-Control":"no-store","Accept-Encoding":"identity"})

def require_identity(headers):
    from fastapi import HTTPException
    status=identity_status(headers)
    if status:raise HTTPException(status,"Invalid or unsupported content encoding",headers={"Cache-Control":"no-store","Accept-Encoding":"identity"})
    return True

def identity_dependency():
    async def check(request:EncodingRequest):
        require_identity(request.scope.get("headers",[]))
    return check
from starlette.requests import Request as EncodingRequest

class StrictIdentityEncoding:
    def __init__(self,app):
        self.app=app
    async def __call__(self,scope,receive,send):
        if scope.get("type")=="http":
            status=identity_status(scope.get("headers",[]))
            if status:return await encoding_rejection(status)(scope,receive,send)
        return await self.app(scope,receive,send)

def install_identity_encoding(app):
    app.add_middleware(StrictIdentityEncoding)
    return app
