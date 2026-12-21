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


def canonical_origin(value):
    host,port=_origin(value)
    if ':' in host: host='['+host+']'
    return 'https://'+host+(':'+str(port) if port!=443 else '')


def origin_inventory(values):
    if isinstance(values,(str,bytes)): raise ValueError('Expected origins')
    rows=tuple(islice(values,101))
    if not 1<=len(rows)<=100: raise ValueError('Invalid inventory')
    return tuple(sorted(set(map(canonical_origin,rows))))


def origin_allowed(value,origins):
    allowed=origin_inventory(origins)
    try: return canonical_origin(value) in allowed
    except ValueError: return False


def origin_header_values(headers):
    rows=tuple(islice(headers,1001))
    if len(rows)>1000 or any(not isinstance(k,bytes) or not isinstance(v,bytes) for k,v in rows): raise ValueError('Invalid headers')
    return tuple(v.decode('latin1') for k,v in rows if k.lower()==b'origin')


def websocket_origin_decision(headers,origins):
    allowed=origin_inventory(origins);rows=origin_header_values(headers)
    if len(rows)!=1: return {'allowed':False,'reason':'missing' if not rows else 'duplicate'}
    try: value=canonical_origin(rows[0])
    except ValueError: return {'allowed':False,'reason':'invalid'}
    return {'allowed':value in allowed,'reason':'allowed' if value in allowed else 'denied'}


def require_websocket_origin(headers,origins):
    if not websocket_origin_decision(headers,origins)['allowed']: raise PermissionError('WebSocket origin denied')
    return canonical_origin(origin_header_values(headers)[0])


def restricted_origins(origins,requested):
    allowed=set(origin_inventory(origins));rows=origin_inventory(requested)
    if not set(rows)<=allowed: raise PermissionError('Origin expansion denied')
    return rows


def origin_changes(before,after):
    a,b=map(lambda v:set(origin_inventory(v)),(before,after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}


def guarded_websocket(app,origins):
    return WebSocketOriginGuard(app,origins=origin_inventory(origins))


def install_websocket_origin_guard(app,origins):
    app.add_middleware(WebSocketOriginGuard,origins=origin_inventory(origins))
    return app
