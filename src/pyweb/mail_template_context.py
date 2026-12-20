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
