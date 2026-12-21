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

def keys():
    return tuple(snapshot())

def get_many(names,default=None):
    if not isinstance(names,(list,tuple)) or len(names)>100 or len(set(names))!=len(names): raise ValueError('Invalid context keys')
    state=snapshot()
    return {_key(k):state.get(k,default) for k in names}

def require(key):
    state=snapshot()
    return state[_key(key)]

def set_many(values):
    from collections.abc import Mapping
    if not isinstance(values,Mapping) or len(values)>100: raise ValueError('Invalid context mapping')
    state=snapshot(); state.update({_key(k):v for k,v in values.items()})
    _context.set(MappingProxyType(state))

def set_if_missing(key,value):
    key=_key(key)
    state=snapshot()
    if key in state: return False
    state[key]=value
    _context.set(MappingProxyType(state))
    return True

def pull(key,default=None):
    state=snapshot()
    value=state.pop(_key(key),default)
    _context.set(MappingProxyType(state))
    return value

def remove_many(names):
    if not isinstance(names,(tuple,list)) or len(names)>100 or len(set(names))!=len(names): raise ValueError('Invalid context selection')
    selected=tuple(map(_key,names));state=snapshot()
    removed=tuple(k for k in selected if k in state)
    for k in removed: del state[k]
    _context.set(MappingProxyType(state))
    return removed

def only(*names):
    state=snapshot()
    return {_key(k):state[k] for k in names if k in state}

def without(*names):
    selected=frozenset(map(_key,names))
    return {k:v for k,v in snapshot().items() if k not in selected}

def replace(values):
    from collections.abc import Mapping
    if not isinstance(values,Mapping) or len(values)>100: raise ValueError('Invalid context mapping')
    _context.set(MappingProxyType({_key(k):v for k,v in values.items()}))
