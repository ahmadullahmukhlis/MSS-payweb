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
