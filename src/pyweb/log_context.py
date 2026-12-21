"""Opt-in structured logging and request correlation without automatic payload logging."""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime,timezone
import json
import logging
import re
import secrets
import math

_FIELDS=ContextVar('pyweb_log_fields',default=())
NAME=re.compile(r'[A-Za-z][A-Za-z0-9_]{0,63}\Z')
DENIED=('password','secret','token','authorization','cookie','credential','api_key')


@contextmanager
def log_context(**fields):
    values=dict(_FIELDS.get())
    for key,value in fields.items():
        if not NAME.fullmatch(key) or any(word in key.lower() for word in DENIED):
            raise ValueError('Invalid or sensitive context field name')
        if type(value) not in (str,int,float,bool,type(None)):
            raise TypeError('Context fields must be JSON scalars')
        if isinstance(value,str) and (len(value)>512 or any(ord(c)<32 or ord(c)==127 for c in value)):
            raise ValueError('Invalid context string')
        if isinstance(value,float) and not math.isfinite(value):
            raise ValueError('Non-finite context number')
        values[key]=value
    if len(values)>32:raise ValueError('Too many context fields')
    token=_FIELDS.set(tuple(values.items()))
    try:yield
    finally:_FIELDS.reset(token)


def current_context():return dict(_FIELDS.get())


class ContextFilter(logging.Filter):
    """Attach to the emitting handler before records cross a thread or queue boundary."""
    def filter(self,record):
        record.pyweb_context=current_context()
        return True


class JsonFormatter(logging.Formatter):
    def format(self,record):
        data={'timestamp':datetime.fromtimestamp(record.created,timezone.utc).isoformat(),
              'level':record.levelname,'logger':record.name,'message':record.getMessage(),
              'context':getattr(record,'pyweb_context',{})}
        # Exception details and arbitrary record extras are deliberately not serialized.
        if record.exc_info and record.exc_info[0]:
            data['exception_type']=record.exc_info[0].__name__
        return json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':'))


def ensure_request_id(scope):
    """Share a server-generated identifier across middleware in either order."""
    state = scope.setdefault('state', {})
    value = state.get('_pyweb_internal_request_id')
    if not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{32}', value):
        value = secrets.token_hex(16)
        state['_pyweb_internal_request_id'] = value
    state['request_id'] = value
    return value


class RequestContextMiddleware:
    """Generate a fresh request ID; never trust a client-supplied correlation ID."""
    def __init__(self,app):self.app=app

    async def __call__(self,scope,receive,send):
        if scope['type']!='http':
            await self.app(scope,receive,send)
            return
        request_id=ensure_request_id(scope)
        async def wrapped(message):
            if message['type']=='http.response.start':
                message=dict(message)
                headers=[(k,v) for k,v in message.get('headers',[]) if k.lower()!=b'x-request-id']
                message['headers']=headers+[(b'x-request-id',request_id.encode('ascii'))]
            await send(message)
        with log_context(request_id=request_id):
            await self.app(scope,receive,wrapped)

def context_value(key,default=None):
    return current_context().get(key,default)

def context_has(key):
    return key in current_context()

def context_select(*keys):
    fields=current_context()
    return {key:fields[key] for key in keys if key in fields}

def context_missing(*keys):
    fields=current_context()
    return tuple(key for key in keys if key not in fields)

@contextmanager
def without_context_fields(*keys):
    token=_FIELDS.set(tuple((k,v) for k,v in _FIELDS.get() if k not in keys))
    try:yield
    finally:_FIELDS.reset(token)

@contextmanager
def isolated_log_context(**fields):
    token=_FIELDS.set(())
    try:
        with log_context(**fields):yield
    finally:_FIELDS.reset(token)

def context_snapshot():
    return tuple(_FIELDS.get())

@contextmanager
def restore_log_context(snapshot):
    if not isinstance(snapshot,tuple) or any(not isinstance(pair,tuple) or len(pair)!=2 or not isinstance(pair[0],str) for pair in snapshot):
        raise ValueError("Invalid context snapshot")
    fields=dict(snapshot)
    if len(fields)!=len(snapshot):raise ValueError("Duplicate context keys")
    with isolated_log_context(**fields):yield

def context_json():
    return json.dumps(current_context(),ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":"))

def context_size():
    return len(context_json().encode("utf-8"))


def validated_context(fields):
    if not isinstance(fields,dict): raise TypeError('Expected context mapping')
    with isolated_log_context(**fields): return current_context()


def merge_context(base,extra):
    base=validated_context(base);extra=validated_context(extra)
    return validated_context({**base,**extra})


def require_context(*keys):
    missing=context_missing(*keys)
    if missing: raise RuntimeError('Required log context missing')
    return context_select(*keys)


def context_with_defaults(defaults):
    return merge_context(defaults,current_context())


def bind_log_callback(callback,**fields):
    if not callable(callback): raise TypeError('Callback required')
    values=merge_context(current_context(),fields)
    def run(*args,**kwargs):
        with isolated_log_context(**values): return callback(*args,**kwargs)
    return run


def bind_async_log_callback(callback,**fields):
    if not callable(callback): raise TypeError('Callback required')
    values=merge_context(current_context(),fields)
    async def run(*args,**kwargs):
        with isolated_log_context(**values): return await callback(*args,**kwargs)
    return run


def configure_context_handler(handler,*,json_format=True):
    if not isinstance(handler,logging.Handler) or type(json_format) is not bool: raise TypeError('Invalid handler configuration')
    if not any(isinstance(f,ContextFilter) for f in handler.filters): handler.addFilter(ContextFilter())
    if json_format: handler.setFormatter(JsonFormatter())
    return handler


def remove_context_filters(handler):
    if not isinstance(handler,logging.Handler): raise TypeError('Expected handler')
    filters=[f for f in handler.filters if isinstance(f,ContextFilter)]
    for f in filters: handler.removeFilter(f)
    return len(filters)


def log_record_context(record):
    if not isinstance(record,logging.LogRecord): raise TypeError('Expected record')
    return validated_context(getattr(record,'pyweb_context',{}))


def context_field_count():
    return len(current_context())

