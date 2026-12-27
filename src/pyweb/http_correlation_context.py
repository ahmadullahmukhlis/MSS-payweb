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

def validate_request_id(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",value):raise ValueError("Invalid request ID")
    return value

def new_request_id():
    return secrets.token_hex(16)

def incoming_request_id(headers):
    values=[v for k,v in headers if k.lower()==b"x-request-id"]
    if len(values)!=1 or not re.fullmatch(rb"[A-Za-z0-9_-]{1,64}",values[0]):return None
    return values[0].decode("ascii")

def select_request_id(headers,*,trust_incoming=False):
    if type(trust_incoming) is not bool:raise ValueError("Invalid trust setting")
    return (incoming_request_id(headers) if trust_incoming else None) or new_request_id()

def current_request_id():
    return request_id.get()

def correlation_scope(value=None):
    from contextlib import contextmanager
    value=new_request_id() if value is None else validate_request_id(value)
    @contextmanager
    def scope():
        token=request_id.set(value)
        try:yield value
        finally:request_id.reset(token)
    return scope()

def correlation_headers(headers=()):
    value=current_request_id()
    cleaned=[(k,v) for k,v in headers if k.lower()!=b"x-request-id"]
    if value is not None:cleaned.append((b"x-request-id",validate_request_id(value).encode("ascii")))
    return cleaned

def require_request_id():
    value=current_request_id()
    if value is None:raise LookupError("No request correlation")
    return validate_request_id(value)

def run_correlated(callback,*args,correlation_id=None,**kwargs):
    if not callable(callback):raise TypeError("Callback required")
    from inspect import isawaitable,iscoroutine
    with correlation_scope(correlation_id):
        result=callback(*args,**kwargs)
        if isawaitable(result):
            if iscoroutine(result):result.close()
            raise TypeError("Use run_correlated_async for awaitable callbacks")
        return result

async def run_correlated_async(callback,*args,correlation_id=None,**kwargs):
    if not callable(callback):raise TypeError("Callback required")
    from inspect import isawaitable
    with correlation_scope(correlation_id):
        result=callback(*args,**kwargs)
        return await result if isawaitable(result) else result

def correlation_outbound_headers(headers=None):
    from collections.abc import Mapping
    if headers is not None and (not isinstance(headers,Mapping) or len(headers)>1000):raise ValueError("Invalid headers")
    result={k:v for k,v in (headers or {}).items() if k.lower()!="x-request-id"}
    value=current_request_id()
    if value is not None:result["X-Request-ID"]=validate_request_id(value)
    return result

def correlation_response(response):
    response.headers["X-Request-ID"]=require_request_id()
    return response

def correlation_log_fields():
    value=current_request_id()
    return {} if value is None else {"request_id":validate_request_id(value)}

def correlation_child_scope():
    return correlation_scope(require_request_id())

def correlation_callback(callback):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError("Expected callback")
    value=require_request_id()
    def wrapped(*args,**kwargs):
        with correlation_scope(value):return sync_call(callback,*args,**kwargs)
    return wrapped
