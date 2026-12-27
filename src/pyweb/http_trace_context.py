import re,secrets
from dataclasses import dataclass
from contextvars import ContextVar
from contextlib import contextmanager

@dataclass(frozen=True)
class TraceContext:
    trace_id:str
    span_id:str
    flags:int
    parent_id:str|None=None

_current=ContextVar('pyweb_trace_context',default=None)

def trace_parse(value):
    if not isinstance(value,str):raise ValueError('Invalid traceparent')
    match=re.fullmatch(r'00-([a-f0-9]{32})-([a-f0-9]{16})-([a-f0-9]{2})',value)
    if not match or int(match[1],16)==0 or int(match[2],16)==0:raise ValueError('Invalid traceparent')
    return TraceContext(match[1],match[2],int(match[3],16))

def trace_format(context):
    if not isinstance(context,TraceContext) or type(context.flags) is not int or not 0<=context.flags<=255:raise ValueError('Invalid trace context')
    value=f'00-{context.trace_id}-{context.span_id}-{context.flags:02x}';trace_parse(value);return value

def trace_root(*,sampled=False):
    if type(sampled) is not bool:raise ValueError('Invalid sampling flag')
    trace_id=secrets.token_hex(16);span_id=secrets.token_hex(8)
    while int(trace_id,16)==0:trace_id=secrets.token_hex(16)
    while int(span_id,16)==0:span_id=secrets.token_hex(8)
    return TraceContext(trace_id,span_id,int(sampled))

def trace_child(parent):
    trace_format(parent);span=secrets.token_hex(8)
    while int(span,16)==0 or span==parent.span_id:span=secrets.token_hex(8)
    return TraceContext(parent.trace_id,span,parent.flags,parent.span_id)

def trace_from_headers(headers,*,trust_incoming=False,sampled=False):
    if type(trust_incoming) is not bool or type(sampled) is not bool:raise ValueError('Invalid trace policy')
    if trust_incoming:
        values=[v for k,v in headers if k.lower()==b'traceparent']
        if len(values)==1:
            try:return trace_child(trace_parse(values[0].decode('ascii')))
            except (ValueError,UnicodeError):pass
    return trace_root(sampled=sampled)

def trace_scope(context=None):
    context=trace_root() if context is None else context;trace_format(context)
    @contextmanager
    def scope():
        token=_current.set(context)
        try:yield context
        finally:_current.reset(token)
    return scope()

def current_trace():
    return _current.get()

def trace_outbound_headers(headers=None):
    context=current_trace();result={k:v for k,v in (headers or {}).items() if k.lower() not in ('traceparent','tracestate','baggage')}
    if context is not None:result['traceparent']=trace_format(trace_child(context))
    return result

def trace_middleware(app,*,trust_incoming=False,sampled=False):
    if not callable(app) or type(trust_incoming) is not bool or type(sampled) is not bool:raise ValueError('Invalid trace middleware')
    async def middleware(scope,receive,send):
        if scope['type']!='http':return await app(scope,receive,send)
        with trace_scope(trace_from_headers(scope.get('headers',()),trust_incoming=trust_incoming,sampled=sampled)):
            return await app(scope,receive,send)
    return middleware

def trace_log_fields():
    ctx=current_trace()
    return {} if ctx is None else {'trace_id':ctx.trace_id,'span_id':ctx.span_id,'parent_span_id':ctx.parent_id,'sampled':bool(ctx.flags&1)}

def require_trace():
    value=current_trace()
    if value is None:raise LookupError("No active trace")
    return value

def trace_child_scope():
    return trace_scope(trace_child(require_trace()))

def run_traced(callback,*args,context=None,**kwargs):
    from .orm_tools import sync_call
    with trace_scope(context):return sync_call(callback,*args,**kwargs)

async def run_traced_async(callback,*args,context=None,**kwargs):
    from inspect import isawaitable
    if not callable(callback):raise TypeError("Expected callback")
    with trace_scope(context):
        result=callback(*args,**kwargs)
        return await result if isawaitable(result) else result

def trace_response(response):
    response.headers["traceparent"]=trace_format(require_trace())
    return response
