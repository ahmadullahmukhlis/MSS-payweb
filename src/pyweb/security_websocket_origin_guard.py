from urllib.parse import urlsplit
from itertools import islice

def _origin(value):
    if not isinstance(value,str) or not 1<=len(value)<=2048 or any(ord(c)<33 or ord(c)>126 for c in value) or any(c in value for c in ("*",chr(92),"?", "#")):raise ValueError("Explicit HTTPS origin required")
    p=urlsplit(value)
    if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None or p.path or "%" in p.netloc or p.port==0 or p.netloc.endswith(":"):raise ValueError("Explicit HTTPS origin required")
    return p.hostname.lower(),443 if p.port is None else p.port

class WebSocketOriginGuard:
    def __init__(self,app,*,origins):
        if isinstance(origins,(str,bytes)):raise ValueError("Expected origins")
        raw=tuple(islice(origins,101))
        if not 1<=len(raw)<=100:raise ValueError("Invalid origin inventory")
        self.app=app
        self.origins=frozenset(raw)
        self._origins=frozenset(_origin(v) for v in raw)
    async def __call__(self,scope,receive,send):
        if scope["type"]=="websocket":
            origins=[v.decode("latin1") for k,v in scope.get("headers",[]) if k.lower()==b"origin"]
            try:allowed=len(origins)==1 and _origin(origins[0]) in self._origins
            except ValueError:allowed=False
            if not allowed:
                await send({"type":"websocket.close","code":1008})
                return
        await self.app(scope,receive,send)
