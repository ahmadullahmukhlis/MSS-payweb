from starlette.responses import JSONResponse
from .http_content_digest_sha256 import digest_parse,digest_require
from .http_request_size_limit import validate_body_budget,read_checked_body,replay_body

def digest_values(headers):
    return tuple(v for k,v in headers if k.lower()==b"content-digest")

def request_digest(headers,*,required=True):
    if type(required) is not bool:raise ValueError("Invalid digest policy")
    values=digest_values(headers)
    if not values and not required:return None
    if len(values)!=1 or len(values[0])>128:raise ValueError("Missing or ambiguous Content-Digest")
    value=values[0].decode("ascii")
    digest_parse(value)
    return value

def digest_methods(methods):
    methods=frozenset(methods)
    if not methods or not methods<={"POST","PUT","PATCH","DELETE"}:raise ValueError("Invalid methods")
    return methods

def digest_required(scope,methods):
    return scope.get("type")=="http" and scope.get("method") in methods

def verify_request_body(body,header):
    if header is None:return body
    return digest_require(body,header)

async def read_verified_body(scope,receive,*,maximum=1048576,required=True):
    header=request_digest(scope.get("headers",[]),required=required)
    body=await read_checked_body(scope,receive,max_bytes=validate_body_budget(maximum))
    return None if body is None else verify_request_body(body,header)

def digest_rejection(status):
    if status not in (400,413):raise ValueError("Invalid status")
    return JSONResponse({"detail":"Invalid content digest or request body"},status_code=status,headers={"Cache-Control":"no-store"})

class ContentDigestMiddleware:
    def __init__(self,app,*,maximum=1048576,methods=("POST","PUT","PATCH"),required=True):
        self.app=app
        self.maximum=validate_body_budget(maximum)
        self.methods=digest_methods(methods)
        if type(required) is not bool:raise ValueError("Invalid policy")
        self.required=required
    async def __call__(self,scope,receive,send):
        if not digest_required(scope,self.methods):return await self.app(scope,receive,send)
        try:body=await read_verified_body(scope,receive,maximum=self.maximum,required=self.required)
        except OverflowError:return await digest_rejection(413)(scope,receive,send)
        except (ValueError,UnicodeError):return await digest_rejection(400)(scope,receive,send)
        if body is not None:return await self.app(scope,replay_body(body,receive),send)

def install_content_digest(app,**options):
    app.add_middleware(ContentDigestMiddleware,**options)
    return app

def digest_dependency(*,maximum=1048576,required=True):
    from starlette.requests import Request
    from fastapi import HTTPException
    validate_body_budget(maximum)
    async def verify(request:Request):
        try:
            header=request_digest(request.scope.get("headers",[]),required=required)
            body=await request.body()
            if len(body)>maximum:raise HTTPException(413,"Request too large")
            verify_request_body(body,header)
        except ValueError:raise HTTPException(400,"Invalid content digest") from None
        return body
    return verify
