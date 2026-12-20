import re
import secrets
from contextvars import ContextVar

request_id=ContextVar("pyweb_request_id",default=None)
_HEADER=re.compile(r"[A-Za-z0-9-]{1,64}")
_ID=re.compile(rb"[A-Za-z0-9_-]{1,64}")

class CorrelationMiddleware:
    def __init__(self,app,*,trust_incoming=False,header="x-request-id"):
        if not callable(app) or type(trust_incoming) is not bool or not isinstance(header,str) or not _HEADER.fullmatch(header):raise ValueError("Invalid correlation policy")
        self.app,self.trust_incoming=app,trust_incoming
        self.header=header.lower().encode("ascii")
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        value=secrets.token_hex(16)
        if self.trust_incoming:
            ids=[v for k,v in scope.get("headers",[]) if k.lower()==self.header]
            if len(ids)==1 and _ID.fullmatch(ids[0]):value=ids[0].decode("ascii")
        token=request_id.set(value)
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower()!=self.header]
                message={**message,"headers":headers+[(self.header,value.encode("ascii"))]}
            await send(message)
        try:return await self.app(scope,receive,wrapped)
        finally:request_id.reset(token)
