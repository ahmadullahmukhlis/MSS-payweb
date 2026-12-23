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

def count():
    return len(snapshot())

def has_all(*names):
    selected=tuple(map(_key,names))
    return all(k in snapshot() for k in selected)

def has_any(*names):
    selected=tuple(map(_key,names))
    return any(k in snapshot() for k in selected)

def missing_keys(*names):
    selected=tuple(map(_key,names))
    state=snapshot()
    return tuple(k for k in selected if k not in state)

def set_defaults(values):
    from collections.abc import Mapping
    if not isinstance(values,Mapping) or len(values)>100: raise ValueError('Invalid context mapping')
    checked={_key(k):v for k,v in values.items()}
    state=snapshot(); added=tuple(k for k in checked if k not in state)
    state.update({k:checked[k] for k in added}); _context.set(MappingProxyType(state))
    return added

def swap(key,value):
    state=snapshot(); key=_key(key)
    if key not in state: raise KeyError(key)
    old=state[key];state[key]=value;_context.set(MappingProxyType(state))
    return old

def compare_and_set(key,expected,value):
    key=_key(key);state=snapshot()
    if key not in state or type(state[key]) is not type(expected) or state[key]!=expected: return False
    state[key]=value;_context.set(MappingProxyType(state));return True

def pull_selected(*names):
    selected=tuple(dict.fromkeys(map(_key,names)));state=snapshot()
    result={k:state.pop(k) for k in selected if k in state};_context.set(MappingProxyType(state));return result

def require_all(*names):
    state=snapshot();selected=tuple(map(_key,names))
    return {k:state[k] for k in selected}

def is_empty():
    return not snapshot()


@contextmanager
def bind_mapping(values):
    """Temporarily overlay a validated mapping, restoring the prior scope."""
    from collections.abc import Mapping
    if not isinstance(values, Mapping) or len(values) > 100:
        raise ValueError("Invalid context mapping")
    checked = {_key(key): value for key, value in values.items()}
    with bind(**checked):
        yield snapshot()


@contextmanager
def without_keys(*names):
    """Temporarily hide selected context values."""
    checked = tuple(map(_key, names))
    state = without(*checked)
    token = _context.set(MappingProxyType(state))
    try:
        yield snapshot()
    finally:
        _context.reset(token)


def capture_selected(*names):
    """Capture explicitly selected context for deferred propagation."""
    from copy import deepcopy
    if len(names) > 100:
        raise ValueError("Invalid context selection")
    checked = tuple(map(_key, names))
    return deepcopy(only(*checked))


def run_with_context(values, callback, *args, **kwargs):
    from .orm_tools import sync_call
    from collections.abc import Mapping
    if not callable(callback) or not isinstance(values, Mapping) or len(values) > 100:
        raise ValueError("Invalid context callback")
    with isolated(**{_key(key): value for key, value in values.items()}):
        return sync_call(callback, *args, **kwargs)


async def run_with_context_async(values, callback, *args, **kwargs):
    from inspect import isawaitable
    from collections.abc import Mapping
    if not callable(callback) or not isinstance(values, Mapping) or len(values) > 100:
        raise ValueError("Invalid context callback")
    with isolated(**{_key(key): value for key, value in values.items()}):
        result = callback(*args, **kwargs)
        return await result if isawaitable(result) else result


def require_type(key, kind):
    if not isinstance(kind, type):
        raise TypeError("Expected type")
    value = require(key)
    if type(value) is not kind:
        raise TypeError("Unexpected context value type")
    return value


def rename_key(old, new):
    old, new = _key(old), _key(new)
    state = snapshot()
    if old not in state:
        raise KeyError(old)
    if new != old and new in state:
        raise ValueError("Context key collision")
    state[new] = state.pop(old)
    _context.set(MappingProxyType(state))


def context_update(key, callback):
    """Replace a context value only after a synchronous callback succeeds."""
    from .orm_tools import sync_call
    from copy import deepcopy
    key = _key(key)
    if not callable(callback):
        raise TypeError("Expected callback")
    result = sync_call(callback, deepcopy(require(key)))
    set_value(key, result)
    return result


def redacted_logging_fields(names, *, redact=(), replacement="[REDACTED]"):
    if not isinstance(names, (tuple, list)) or not isinstance(redact, (tuple, list)) or len(names) > 100 or len(redact) > 100:
        raise ValueError("Invalid logging field selection")
    selected = tuple(map(_key, names))
    hidden = set(map(_key, redact))
    state = snapshot()
    return {key: replacement if key in hidden else state[key] for key in selected if key in state}


def context_diff(before, after):
    """Report key-level changes without copying arbitrary context values to logs."""
    from collections.abc import Mapping
    if not isinstance(before, Mapping) or not isinstance(after, Mapping) or len(before) > 100 or len(after) > 100:
        raise ValueError("Invalid context inventory")
    for key in (*before, *after):
        _key(key)
    return {"added": tuple(key for key in after if key not in before),
            "removed": tuple(key for key in before if key not in after),
            "changed": tuple(key for key in before if key in after and (type(before[key]) is not type(after[key]) or before[key] != after[key]))}
