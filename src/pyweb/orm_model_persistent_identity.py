from sqlalchemy import inspect

def persistent_identity(instance,*,allow_detached=False):
    if type(allow_detached) is not bool:raise ValueError("Invalid identity policy")
    state=inspect(instance)
    if not (state.persistent or (allow_detached and state.detached)) or state.identity is None:raise ValueError("Persistent attached instance required")
    return tuple(state.identity)

def same_identity(left,right,*,allow_detached=False,same_session=False):
    if type(allow_detached) is not bool or type(same_session) is not bool:raise ValueError("Invalid identity policy")
    a,b=inspect(left),inspect(right)
    valid=lambda s:s.persistent or (allow_detached and s.detached)
    return bool(valid(a) and valid(b) and a.identity_key is not None and a.mapper is b.mapper and a.identity_key==b.identity_key and (not same_session or (a.session is not None and a.session is b.session)))
