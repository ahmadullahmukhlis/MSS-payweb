import re
import secrets
from contextvars import ContextVar

request_id=ContextVar("pyweb_request_id",default=None)

class CorrelationMiddleware:
    def __init__(self,app,*,trust_incoming=False):
        self.app,self.trust_incoming=app,trust_incoming
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http": return await self.app(scope,receive,send)
        value=secrets.token_hex(16)
        if self.trust_incoming:
            ids=[v for k,v in scope.get("headers",[]) if k.lower()==b"x-request-id"]
            if len(ids)==1 and re.fullmatch(rb"[A-Za-z0-9_-]{1,64}",ids[0]): value=ids[0].decode()
        token=request_id.set(value)
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower()!=b"x-request-id"]
                message={**message,"headers":headers+[(b"x-request-id",value.encode())]}
            await send(message)
        try: return await self.app(scope,receive,wrapped)
        finally: request_id.reset(token)
