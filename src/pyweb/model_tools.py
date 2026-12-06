"""Explicit mass assignment, safe casts and ORM lifecycle observers."""
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from sqlalchemy import event, inspect
from sqlalchemy.orm import object_session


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
    converted = {key: casts[key](value) if key in casts else value for key, value in values.items()}
    for key, value in converted.items():
        setattr(model, key, value)
    return model


def observe(model, observer):
    """Register callbacks named before_insert, after_insert, before_update,
    after_update, before_delete or after_delete. Return an unregister function.
    Callbacks receive (target, connection), inside the flushing transaction.
    """
    listeners = []
    for phase in ('before', 'after'):
        for operation in ('insert', 'update', 'delete'):
            name = f'{phase}_{operation}'
            callback = getattr(observer, name, None)
            if callback is None:
                continue
            if not callable(callback):
                raise TypeError(f'{name} must be callable')
            def listener(mapper, connection, target, callback=callback, operation=operation):
                if operation == 'update' and not object_session(target).is_modified(target, include_collections=False):
                    return
                callback(target, connection)
            listeners.append((name, listener))
    for name, listener in listeners:
        event.listen(model, name, listener)
    def remove():
        for name, listener in listeners:
            if event.contains(model, name, listener):
                event.remove(model, name, listener)
    return remove
