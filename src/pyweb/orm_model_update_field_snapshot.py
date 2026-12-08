from sqlalchemy import inspect

def field_changes(instance,*,allowed):
    state=inspect(instance)
    names=tuple(allowed)
    if not names or len(set(names))!=len(names) or any(n not in state.mapper.column_attrs for n in names):raise ValueError("Invalid field policy")
    hidden=set(getattr(type(instance),"__hidden__",()))|{"password_hash","digest","secret"}
    if hidden.intersection(names):raise ValueError("Sensitive field")
    changes={}
    for name in names:
        history=state.attrs[name].history
        if history.has_changes():
            changes[name]={"previous_known":bool(history.deleted),"previous":history.deleted[0] if history.deleted else None,"current":history.added[0] if history.added else None}
    return changes
