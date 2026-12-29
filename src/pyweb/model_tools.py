"""Explicit mass assignment, safe casts and ORM lifecycle observers."""
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from sqlalchemy import event, inspect
from sqlalchemy.orm import object_session
from inspect import iscoroutinefunction


def boolean(value):
    if isinstance(value, bool):
        return value
    if type(value) is int and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in ('true', '1'):
            return True
        if normalized in ('false', '0'):
            return False
    raise ValueError('Expected a boolean')


def decimal(value):
    if isinstance(value, bool) or not isinstance(value, (Decimal, str, int)):
        raise ValueError('Expected a decimal string, integer or Decimal')
    try:
        result = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError('Invalid decimal') from exc
    if not result.is_finite():
        raise ValueError('Expected a finite decimal')
    return result


def fill(model, values: Mapping):
    if not isinstance(values, Mapping):
        raise TypeError('Expected a mapping')
    allowed = set(getattr(type(model), '__fillable__', ()))
    columns = {column.key for column in inspect(type(model)).column_attrs}
    casts = getattr(type(model), '__casts__', {})
    if any(not isinstance(key, str) or key not in allowed or key not in columns for key in values):
        raise ValueError('Unfillable attribute')
    from .orm_tools import sync_call
    converted = {key: sync_call(casts[key],value) if key in casts else value for key, value in values.items()}
    for key, value in converted.items():
        setattr(model, key, value)
    return model


def observe(model, observer):
    """Register callbacks named before_insert, after_insert, before_update,
    after_update, before_delete or after_delete, plus before/after_soft_delete
    and before/after_restore for SoftDeletes models. Return an unregister function.
    Transition callbacks require known old and new deleted_at values in ORM
    history; they do not perform lazy reads or cover bulk SQL updates.
    Callbacks receive (target, connection), inside the flushing transaction.
    """
    if not isinstance(model,type) or inspect(model,raiseerr=False) is None:raise TypeError("Expected mapped model")
    listeners = []
    for phase in ('before', 'after'):
        for operation in ('insert', 'update', 'delete', 'soft_delete', 'restore'):
            name = f'{phase}_{operation}'
            callback = getattr(observer, name, None)
            if callback is None:
                continue
            if not callable(callback) or iscoroutinefunction(callback) or iscoroutinefunction(getattr(callback,"__call__",None)):
                raise TypeError(f'{name} must be synchronous')
            if operation in ('soft_delete','restore'):
                from .database import SoftDeletes
                if not issubclass(model,SoftDeletes):
                    raise TypeError("Transition observers require SoftDeletes")
            def listener(mapper, connection, target, callback=callback, operation=operation):
                if operation in ('soft_delete','restore'):
                    history=inspect(target).attrs.deleted_at.history
                    if len(history.deleted)!=1 or len(history.added)!=1:
                        return
                    previous,current=history.deleted[0],history.added[0]
                    if operation=='soft_delete' and not (previous is None and current is not None):
                        return
                    if operation=='restore' and not (previous is not None and current is None):
                        return
                if operation == 'update':
                    session=object_session(target)
                    if session is None or not session.is_modified(target,include_collections=False):return
                from .orm_tools import sync_call
                sync_call(callback,target,connection)
            event_name=f'{phase}_update' if operation in ('soft_delete','restore') else name
            listeners.append((event_name, listener))
    if not listeners:raise ValueError("No model lifecycle callbacks")
    installed=[]
    try:
        for name, listener in listeners:
            event.listen(model,name,listener)
            installed.append((name,listener))
    except BaseException:
        for name,listener in reversed(installed):
            if event.contains(model,name,listener):event.remove(model,name,listener)
        raise
    def remove():
        for name, listener in listeners:
            if event.contains(model, name, listener):
                event.remove(model, name, listener)
    return remove

def fillable_fields(model):
    cls=model if isinstance(model,type) else type(model)
    columns=set(inspect(cls).column_attrs.keys())
    return tuple(k for k in dict.fromkeys(getattr(cls,'__fillable__',())) if k in columns)

def is_fillable(model,key):
    return isinstance(key,str) and key in fillable_fields(model)

def unfillable_fields(model,values):
    if not isinstance(values,Mapping): raise TypeError('Expected mapping')
    return tuple(key for key in values if not is_fillable(model,key))

def fillable_values(model,values):
    if not isinstance(values,Mapping): raise TypeError('Expected mapping')
    return {k:v for k,v in values.items() if is_fillable(model,k)}

def cast_fields(model,values):
    from .orm_tools import sync_call
    if unfillable_fields(model,values): raise ValueError('Unfillable attribute')
    cls=model if isinstance(model,type) else type(model)
    casts=getattr(cls,'__casts__',{})
    return {k:sync_call(casts[k],v) if k in casts else v for k,v in values.items()}

def fill_checked(model,values):
    converted=cast_fields(model,values)
    for key,value in converted.items(): setattr(model,key,value)
    return model

def fill_if_missing(model,values):
    converted=cast_fields(model,values)
    for key,value in converted.items():
        if getattr(model,key,None) is None: setattr(model,key,value)
    return model

def fillable_snapshot(model):
    from copy import deepcopy
    return {key:deepcopy(getattr(model,key)) for key in fillable_fields(model)}

def assignment_diff(model,values):
    converted=cast_fields(model,values)
    return {k:{'before':getattr(model,k),'after':v} for k,v in converted.items() if type(getattr(model,k)) is not type(v) or getattr(model,k)!=v}

def fill_many(models,values):
    if not isinstance(models,(list,tuple)) or not isinstance(values,(list,tuple)) or len(models)!=len(values) or len(models)>100: raise ValueError('Invalid assignment batch')
    prepared=[cast_fields(model,row) for model,row in zip(models,values)]
    for model,row in zip(models,prepared):
        for key,value in row.items(): setattr(model,key,value)
    return tuple(models)

def has_fillable_fields(model,*keys):
    return all(is_fillable(model,k) for k in keys)

def missing_fillable_fields(model,values):
    if not isinstance(values,Mapping): raise TypeError('Expected mapping')
    return tuple(k for k in fillable_fields(model) if k not in values)

def fillable_only(model,*keys):
    if any(not is_fillable(model,k) for k in keys): raise ValueError('Unfillable attribute')
    from copy import deepcopy
    return {k:deepcopy(getattr(model,k)) for k in dict.fromkeys(keys)}

def fillable_except(model,*keys):
    if any(not is_fillable(model,k) for k in keys): raise ValueError('Unfillable attribute')
    return {k:v for k,v in fillable_snapshot(model).items() if k not in keys}

def fillable_cast_names(model):
    cls=model if isinstance(model,type) else type(model)
    return tuple(k for k in fillable_fields(model) if k in getattr(cls,'__casts__',{}))

def fillable_changed_fields(model,values):
    return tuple(assignment_diff(model,values))

def fillable_has_changes(model,values):
    return bool(assignment_diff(model,values))

def fillable_patch(model,values):
    return {k:row['after'] for k,row in assignment_diff(model,values).items()}

def fill_changed(model,values):
    for key,value in fillable_patch(model,values).items(): setattr(model,key,value)
    return model

def require_fillable_fields(model,values):
    if unfillable_fields(model,values) or missing_fillable_fields(model,values): raise ValueError('Invalid complete assignment')
    return cast_fields(model,values)

def fillable_column_metadata(model):
    cls=model if isinstance(model,type) else type(model)
    return {k:{'nullable':inspect(cls).column_attrs[k].columns[0].nullable,'cast':k in getattr(cls,'__casts__',{})} for k in fillable_fields(model)}

def fillable_required(model):
    return tuple(k for k,v in fillable_column_metadata(model).items() if not v['nullable'])

def fillable_null_fields(model):
    return tuple(k for k,v in fillable_snapshot(model).items() if v is None)

def fillable_select_casts(model,keys):
    cls=model if isinstance(model,type) else type(model)
    if not isinstance(keys,(list,tuple)) or any(not is_fillable(model,k) for k in keys): raise ValueError('Unfillable attribute')
    casts=getattr(cls,'__casts__',{})
    return {k:casts[k] for k in keys if k in casts}

def fillable_validate_required(model,values):
    converted=cast_fields(model,values)
    if any(k not in converted or converted[k] is None for k in fillable_required(model)): raise ValueError('Required fields missing')
    return converted

def fillable_compare(model,expected):
    converted=cast_fields(model,expected)
    return all(type(getattr(model,k)) is type(v) and getattr(model,k)==v for k,v in converted.items())

def fill_compare_and_set(model,expected,values):
    converted=cast_fields(model,values)
    if not fillable_compare(model,expected): return False
    for key,value in converted.items(): setattr(model,key,value)
    return True

def fill_transform(model,transforms):
    from .orm_tools import sync_call
    from copy import deepcopy
    if not isinstance(transforms,Mapping) or unfillable_fields(model,transforms) or any(not callable(fn) for fn in transforms.values()): raise ValueError('Invalid transformations')
    return fill_checked(model,{k:sync_call(fn,deepcopy(getattr(model,k))) for k,fn in transforms.items()})

def fill_with_defaults(model,values,defaults):
    prepared=cast_fields(model,{**defaults,**values})
    for k,v in prepared.items(): setattr(model,k,v)
    return model

def fillable_assignment_report(model,values):
    from copy import deepcopy
    patch=assignment_diff(model,values)
    return {'changed':tuple(patch),'changes':deepcopy(patch),'unchanged':tuple(k for k in values if k not in patch)}

def observe_transaction_events(session,*,after_commit=None,after_rollback=None):
    """Observe the outcome of the root transaction, not a released savepoint.

    Callbacks receive no ORM state. A post-commit exception cannot undo the
    committed transaction. The returned function removes both subscriptions.
    """
    from sqlalchemy.orm import Session
    from .orm_tools import sync_call
    if not isinstance(session,Session):raise TypeError("Expected synchronous session")
    callbacks={"after_commit":after_commit,"after_rollback":after_rollback}
    if all(v is None for v in callbacks.values()) or any(v is not None and (not callable(v) or iscoroutinefunction(v) or iscoroutinefunction(getattr(v,"__call__",None))) for v in callbacks.values()):
        raise TypeError("Expected synchronous outcome callbacks")
    listeners=[]
    try:
        for name,callback in callbacks.items():
            if callback is None:continue
            def listener(current,callback=callback):
                if not current.in_nested_transaction():sync_call(callback)
            event.listen(session,name,listener)
            listeners.append((name,listener))
    except BaseException:
        for name,listener in reversed(listeners):event.remove(session,name,listener)
        raise
    def remove():
        for name,listener in listeners:
            if event.contains(session,name,listener):event.remove(session,name,listener)
    return remove
