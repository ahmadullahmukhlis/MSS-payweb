"""Portable environment variable names and namespaced settings."""
import re
from itertools import islice
_KEY=re.compile(r"[A-Z_][A-Z0-9_]{0,127}",re.ASCII)
def env_key(value):
    if not isinstance(value,str) or not _KEY.fullmatch(value): raise ValueError("Invalid environment key")
    return value
def env_namespace(prefix,key): return env_key(env_key(prefix)+"_"+env_key(key))
def env_has_namespace(key,prefix): return env_key(key).startswith(env_key(prefix)+"_")
def env_strip_namespace(key,prefix):
    if not env_has_namespace(key,prefix): raise ValueError("Wrong namespace")
    return env_key(key[len(prefix)+1:])
def env_keys(values):
    if not isinstance(values,dict) or len(values)>1000: raise ValueError("Invalid environment mapping")
    return tuple(map(env_key,values))
def env_select(values,prefix):
    return {env_strip_namespace(k,prefix):values[k] for k in env_keys(values) if env_has_namespace(k,prefix)}
def env_attach(values,prefix): return {env_namespace(prefix,k):values[k] for k in env_keys(values)}
def env_missing(values,required):
    keys=set(env_keys(values)); rows=tuple(islice(required,1001))
    if len(rows)>1000: raise ValueError("Required keys exceed limit")
    return tuple(dict.fromkeys(k for k in map(env_key,rows) if k not in keys))
def env_require(values,required):
    if env_missing(values,required): raise ValueError("Required environment key absent")
    return dict(values)
def env_unknown(values,allowed):
    rows=tuple(islice(allowed,1001))
    if len(rows)>1000: raise ValueError("Allowed keys exceed limit")
    known=set(map(env_key,rows))
    return tuple(k for k in env_keys(values) if k not in known)
