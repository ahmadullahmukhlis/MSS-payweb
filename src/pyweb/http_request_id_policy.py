import re
from uuid import uuid4

def request_id(value=None):
    if value is None:
        return uuid4().hex
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}",value):
        raise ValueError("Invalid request identifier")
    return value

class RequestIdMiddleware:
    def __init__(self,app):
        self.app=app
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        identifier=request_id()
        scope.setdefault("state",{})["request_id"]=identifier
        async def wrapped(message):
            if message["type"]=="http.response.start":
                headers=[(k,v) for k,v in message.get("headers",[]) if k.lower()!=b"x-request-id"]
                message={**message,"headers":headers+[(b"x-request-id",identifier.encode("ascii"))]}
            await send(message)
        await self.app(scope,receive,wrapped)
