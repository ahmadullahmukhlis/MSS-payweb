from collections.abc import Mapping

def validate_keys(value, *, required=(), optional=()):
    if not isinstance(value,Mapping): return False
    required,optional=set(required),set(optional)
    if any(not isinstance(k,str) for k in required|optional): raise ValueError("Invalid schema")
    actual=set(value)
    return required<=actual and actual<=required|optional
