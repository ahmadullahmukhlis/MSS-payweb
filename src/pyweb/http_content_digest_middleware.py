import asyncio
from itertools import islice

from starlette.responses import JSONResponse
from .http_content_digest_sha256 import digest_parse,digest_require
from .http_request_size_limit import validate_body_budget,read_checked_body,replay_body

def digest_values(headers):
    rows=tuple(islice(headers,1025))
    if len(rows)>1024:
        raise ValueError("Header count exceeded")
    total=0
    values=[]
    for row in rows:
        if not isinstance(row,(tuple,list)) or len(row)!=2:
            raise ValueError("Invalid header pair")
        name,value=row
        if not isinstance(name,bytes) or not isinstance(value,bytes):
            raise ValueError("Invalid headers")
        total+=len(name)+len(value)
        if total>65536:
            raise ValueError("Header byte budget exceeded")
        if name.lower()==b"content-digest":
            values.append(value)
    return tuple(values)

def request_digest(headers,*,required=True):
    if type(required) is not bool:raise ValueError("Invalid digest policy")
    values=digest_values(headers)
    if not values and not required:return None
    if len(values)!=1 or len(values[0])>128:raise ValueError("Missing or ambiguous Content-Digest")
    value=values[0].decode("ascii")
    digest_parse(value)
    return value

def digest_methods(methods):
    if isinstance(methods,(str,bytes)):
        raise ValueError("Invalid methods")
    rows=tuple(islice(methods,17))
    if len(rows)>16 or any(not isinstance(v,str) for v in rows):
        raise ValueError("Invalid methods")
    methods=frozenset(rows)
    if not methods or not methods<={"POST","PUT","PATCH","DELETE"}:raise ValueError("Invalid methods")
    return methods

def digest_required(scope,methods):
    return scope.get("type")=="http" and scope.get("method") in methods

def verify_request_body(body,header):
    if header is None:return body
    return digest_require(body,header)

class DigestIntakeTimeout(TimeoutError):
    pass

async def read_verified_body(scope,receive,*,maximum=1048576,required=True,max_messages=10000,seconds=10):
    from .http_request_size_limit import validate_message_budget
    from .http_body_deadline import body_deadline
    maximum=validate_body_budget(maximum)
    validate_message_budget(max_messages)
    seconds=body_deadline(seconds)
    # Snapshot once: digest verification and body framing must inspect the same headers.
    headers=tuple(islice(scope.get("headers",[]),1025))
    header=request_digest(headers,required=required)
    timer=asyncio.timeout(seconds)
    try:
        async with timer:
            body=await read_checked_body({**scope,"headers":headers},receive,max_bytes=maximum,max_messages=max_messages)
    except TimeoutError as exc:
        if timer.expired():
            raise DigestIntakeTimeout("Digest intake timed out") from exc
        raise
    return None if body is None else verify_request_body(body,header)

def digest_rejection(status):
    if status not in (400,408,413):raise ValueError("Invalid status")
    return JSONResponse({"detail":"Request body timed out" if status==408 else "Invalid content digest or request body"},status_code=status,headers={"Cache-Control":"no-store"})

class ContentDigestMiddleware:
    def __init__(self,app,*,maximum=1048576,methods=("POST","PUT","PATCH"),required=True,max_messages=10000,seconds=10):
        from .http_body_deadline import body_deadline
        from .http_request_size_limit import validate_message_budget
        if not callable(app):
            raise TypeError("Expected ASGI application")
        self.app=app
        self.seconds=body_deadline(seconds)
        self.max_messages=validate_message_budget(max_messages)
        self.maximum=validate_body_budget(maximum)
        self.methods=digest_methods(methods)
        if type(required) is not bool:raise ValueError("Invalid policy")
        self.required=required
    async def __call__(self,scope,receive,send):
        if not digest_required(scope,self.methods):return await self.app(scope,receive,send)
        try:body=await read_verified_body(scope,receive,maximum=self.maximum,required=self.required,max_messages=self.max_messages,seconds=self.seconds)
        except DigestIntakeTimeout:return await digest_rejection(408)(scope,receive,send)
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
