from contextvars import ContextVar
from contextlib import contextmanager
from types import MappingProxyType
import re,uuid
_context=ContextVar("pyweb_request_context",default=None)
def snapshot():return dict(_context.get() or {})
def get(key,default=None):return snapshot().get(key,default)
def contains(key):return key in snapshot()
def _key(key):
    if not isinstance(key,str) or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_.-]{0,63}",key):raise ValueError("Invalid context key")
    return key
def set_value(key,value):
    state=snapshot();state[_key(key)]=value
    _context.set(MappingProxyType(state))
def remove(key):
    state=snapshot();state.pop(key,None);_context.set(MappingProxyType(state))
def clear():_context.set(None)
@contextmanager
def bind(**values):
    state=snapshot();state.update({_key(k):v for k,v in values.items()})
    token=_context.set(MappingProxyType(state))
    try:yield snapshot()
    finally:_context.reset(token)
@contextmanager
def isolated(**values):
    token=_context.set(None)
    try:
        with bind(**values):yield snapshot()
    finally:_context.reset(token)
def new_request_id():return uuid.uuid4().hex
def request_id():return get("request_id")
def ensure_request_id():
    value=request_id()
    if value is None:value=new_request_id();set_value("request_id",value)
    return value
def logging_fields(*keys):return {key:get(key) for key in keys if contains(key)}
