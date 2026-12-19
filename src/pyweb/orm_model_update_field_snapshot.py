from sqlalchemy import inspect
from copy import deepcopy
from itertools import islice

def field_changes(instance,*,allowed):
    state=inspect(instance)
    if isinstance(allowed,str): raise ValueError("Expected field inventory")
    names=tuple(islice(allowed,65))
    if not 1<=len(names)<=64 or any(not isinstance(n,str) or n not in state.mapper.column_attrs for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid field policy")
    hidden=set(getattr(type(instance),"__hidden__",()))|{"password_hash","digest","secret"}
    if hidden.intersection(names): raise ValueError("Sensitive field")
    changes={}
    for name in names:
        history=state.attrs[name].history
        if history.has_changes():
            changes[name]={"previous_known":bool(history.deleted),"previous":deepcopy(history.deleted[0]) if history.deleted else None,"current":deepcopy(history.added[0]) if history.added else None}
    return changes
