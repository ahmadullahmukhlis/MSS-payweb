from sqlalchemy import inspect

def persistent_identity(instance):
    state=inspect(instance)
    if not state.persistent or state.identity is None:raise ValueError("Persistent attached instance required")
    return tuple(state.identity)

def same_identity(left,right):
    a,b=inspect(left),inspect(right)
    return a.mapper is b.mapper and a.persistent and b.persistent and a.identity_key==b.identity_key
