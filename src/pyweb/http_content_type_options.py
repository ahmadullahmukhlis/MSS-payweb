"""Strict X-Content-Type-Options response and configuration helpers."""
from collections.abc import Mapping

HEADER="X-Content-Type-Options"
_KEY=HEADER.lower()

def parse_options(value):
    if not isinstance(value,str) or len(value)>64 or value.strip(" \t").lower()!="nosniff":
        raise ValueError("Invalid X-Content-Type-Options")
    return "nosniff"

def valid_options(value):
    try: parse_options(value)
    except ValueError: return False
    return True

def _headers(headers):
    if not isinstance(headers,Mapping) or len(headers)>1000: raise ValueError("Invalid headers")
    if any(not isinstance(key,str) or not isinstance(value,str) for key,value in headers.items()):
        raise ValueError("Expected string header mapping")
    return dict(headers)

def option_values(headers):
    return tuple(value for key,value in _headers(headers).items() if key.lower()==_KEY)

def has_nosniff(headers):
    values=option_values(headers)
    return len(values)==1 and valid_options(values[0])

def require_nosniff(headers):
    if not has_nosniff(headers): raise ValueError("Exactly one nosniff header required")
    return _headers(headers)

def remove_options(headers):
    return {key:value for key,value in _headers(headers).items() if key.lower()!=_KEY}

def set_nosniff(headers):
    result=remove_options(headers)
    result[HEADER]="nosniff"
    return result

def options_header():
    return {HEADER:"nosniff"}

def options_report(headers):
    values=option_values(headers)
    return {"present":bool(values),"duplicate":len(values)>1,"valid":len(values)==1 and valid_options(values[0])}

def enforce_options(headers,*,enabled=True):
    if type(enabled) is not bool: raise ValueError("Invalid policy")
    return set_nosniff(headers) if enabled else _headers(headers)

def nosniff_raw_headers(headers):
    from itertools import islice
    rows=tuple(islice(headers,1001))
    if len(rows)>1000:raise ValueError("Header budget exceeded")
    return [(k,v) for k,v in rows if k.lower()!=b"x-content-type-options"]+[(b"x-content-type-options",b"nosniff")]

def nosniff_response(response):
    response.raw_headers=nosniff_raw_headers(response.raw_headers)
    return response

class NosniffMiddleware:
    def __init__(self,app,*,enabled=True):
        if not callable(app) or type(enabled) is not bool:raise ValueError("Invalid policy")
        self.app,self.enabled=app,enabled
    async def __call__(self,scope,receive,send):
        if not self.enabled or scope.get("type")!="http":
            return await self.app(scope,receive,send)
        async def wrapped(message):
            if message["type"]=="http.response.start":
                message={**message,"headers":nosniff_raw_headers(message.get("headers",()))}
            await send(message)
        return await self.app(scope,receive,wrapped)

def install_nosniff(app,**options):
    app.add_middleware(NosniffMiddleware,**options)
    return app
