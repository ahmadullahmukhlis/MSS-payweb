from collections.abc import Mapping
from copy import deepcopy

def template_context(values, *, required=(), defaults=None, allowed=None):
    if not isinstance(values,Mapping) or (defaults is not None and not isinstance(defaults,Mapping)):
        raise TypeError("Expected mapping")
    result=dict(defaults or {})
    result.update(values)
    if any(not isinstance(k,str) or not k.isidentifier() for k in result):
        raise ValueError("Invalid context key")
    from itertools import islice
    if len(result)>1000:raise ValueError('Context exceeds budget')
    if allowed is not None:
        if isinstance(allowed,(str,bytes)):raise ValueError('Invalid allowed keys')
        allowed=tuple(islice(allowed,1001))
        if len(allowed)>1000 or any(not isinstance(k,str) or not k.isidentifier() for k in allowed) or not set(result)<=set(allowed):raise ValueError('Unexpected context key')
    if isinstance(required,(str,bytes)): raise TypeError("Expected required keys")
    required=tuple(islice(required,1001))
    if len(required)>1000 or any(not isinstance(k,str) for k in required):raise ValueError('Invalid required keys')
    if any(k not in result or result[k] is None for k in required):
        raise ValueError("Missing template context")
    return deepcopy(result)

def required_context(values,*keys):
    return template_context(values,required=keys)

def context_missing(values,keys):
    if not isinstance(values,Mapping) or not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid context selection')
    return tuple(k for k in dict.fromkeys(keys) if k not in values or values[k] is None)

def context_only(values,keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid keys')
    return template_context({k:values[k] for k in keys if k in values})

def context_except(values,keys):
    if not isinstance(keys,(list,tuple)) or len(keys)>1000 or any(not isinstance(k,str) for k in keys): raise ValueError('Invalid keys')
    return template_context({k:v for k,v in values.items() if k not in keys})

def context_merge(*layers):
    if not 1<=len(layers)<=32 or any(not isinstance(layer,Mapping) for layer in layers): raise ValueError('Invalid context layers')
    result={}
    for layer in layers: result.update(template_context(layer))
    return template_context(result)

def context_defaults(values,defaults):
    return template_context(values,defaults=defaults)

def context_validate(values,**options):
    try: template_context(values,**options)
    except (ValueError,TypeError): return False
    return True

def context_batch(values,**options):
    if not isinstance(values,(list,tuple)) or len(values)>100: raise ValueError('Invalid context batch')
    return tuple(template_context(value,**options) for value in values)

def context_with(values,key,value):
    return template_context({**template_context(values),key:value})

def context_json(values,*,max_bytes=65536):
    from .json_serialization import dumps
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError('Invalid context budget')
    raw=dumps(template_context(values))
    if len(raw.encode('utf-8'))>max_bytes: raise ValueError('Context exceeds budget')
    return raw
