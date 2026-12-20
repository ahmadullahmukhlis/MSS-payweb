from collections.abc import Mapping
from copy import deepcopy

def template_context(values, *, required=(), defaults=None):
    if not isinstance(values,Mapping) or (defaults is not None and not isinstance(defaults,Mapping)):
        raise TypeError("Expected mapping")
    result=dict(defaults or {})
    result.update(values)
    if any(not isinstance(k,str) or not k.isidentifier() for k in result):
        raise ValueError("Invalid context key")
    if isinstance(required,str): raise TypeError("Expected required keys")
    if any(k not in result or result[k] is None for k in required):
        raise ValueError("Missing template context")
    return deepcopy(result)
