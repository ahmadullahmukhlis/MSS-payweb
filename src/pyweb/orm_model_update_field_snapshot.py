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

def audit_field_policy(instance,fields):
    if isinstance(fields,(str,bytes)):raise ValueError("Expected field inventory")
    fields=tuple(islice(fields,65))
    state=inspect(instance)
    if not 1<=len(fields)<=64 or len(set(fields))!=len(fields) or any(not isinstance(k,str) or k not in state.mapper.column_attrs for k in fields):raise ValueError("Invalid field policy")
    hidden=set(getattr(type(instance),"__hidden__",()))|{"password_hash","digest","secret"}
    if hidden.intersection(fields):raise ValueError("Sensitive field")
    return fields

def audit_field_values(instance,fields):
    from sqlalchemy.orm.attributes import NO_VALUE
    state=inspect(instance)
    fields=audit_field_policy(instance,fields)
    values={}
    for key in fields:
        value=state.attrs[key].loaded_value
        if value is NO_VALUE:raise ValueError("Field is not loaded")
        values[key]=deepcopy(value)
    return values

def audit_field_delta(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict) or before.keys()!=after.keys():raise ValueError("Snapshot field mismatch")
    return {key:{"previous_known":True,"previous":deepcopy(before[key]),"current":deepcopy(after[key])} for key in before if before[key]!=after[key]}

def audit_change_fields(instance,fields):
    return tuple(field_changes(instance,allowed=audit_field_policy(instance,fields)))

def audit_require_known(changes):
    if any(row["previous_known"] is not True for row in changes.values()):raise ValueError("Previous value unknown")
    return changes

def audit_change_filter(changes,fields):
    if not isinstance(fields,(list,tuple)) or any(k not in changes for k in fields):raise ValueError("Invalid change selection")
    return {k:deepcopy(changes[k]) for k in fields}

def audit_change_document(instance,fields,*,actor,authorize):
    from .orm_tools import sync_call
    fields=audit_field_policy(instance,fields)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,type(instance),key) is not True for key in fields):raise PermissionError("Audit denied")
    state=inspect(instance)
    if state.identity is None:raise ValueError("Persistent identity required")
    return {"model":state.mapper.class_.__name__,"identity":tuple(state.identity),"changes":field_changes(instance,allowed=fields)}

def audit_change_summary(changes):
    return {"count":len(changes),"fields":tuple(changes),"unknown_previous":tuple(k for k,row in changes.items() if not row["previous_known"])}

def audit_flush_record(session,instance,fields,record,*,actor,authorize):
    from .orm_tools import sync_call
    if not session.in_transaction() or inspect(instance).session is not session:raise RuntimeError("Attached transaction required")
    document=audit_change_document(instance,fields,actor=actor,authorize=authorize)
    # The caller owns the transaction and must roll back if the recorder fails.
    sync_call(record,session,document)
    session.flush()
    return document

def audit_snapshot_action(instance,fields,callback):
    from .orm_tools import sync_call
    fields=audit_field_policy(instance,fields)
    before=audit_field_values(instance,fields)
    result=sync_call(callback,instance)
    return {"result":result,"changes":audit_field_delta(before,audit_field_values(instance,fields))}


async def audit_async_snapshot_action(instance,fields,callback):
    """Capture loaded field changes around an awaitable model action."""
    from inspect import isawaitable
    if not callable(callback):raise TypeError("Expected callback")
    fields=audit_field_policy(instance,fields)
    before=audit_field_values(instance,fields)
    result=callback(instance)
    if isawaitable(result):result=await result
    return {"result":result,"changes":audit_field_delta(before,audit_field_values(instance,fields))}


async def audit_async_flush_record(session,instance,fields,record,*,actor,authorize):
    """Record approved changes and flush in the caller's active transaction."""
    from sqlalchemy.ext.asyncio import AsyncSession
    from inspect import isawaitable
    if not isinstance(session,AsyncSession) or not session.in_transaction() or inspect(instance).session is not session.sync_session:
        raise RuntimeError("Attached async transaction required")
    if not callable(record):raise TypeError("Expected recorder")
    fields=audit_field_policy(instance,fields)
    if actor is None or not callable(authorize):raise PermissionError("Audit denied")
    for key in fields:
        decision=authorize(actor,type(instance),key)
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Audit denied")
    document=audit_change_document(instance,fields,actor=actor,authorize=lambda *args:True)
    value=record(session,deepcopy(document))
    if isawaitable(value):await value
    await session.flush()
    return document
