"""Support loaded-only resource fields, conditional attributes, null suppression, computed fields and collision-safe conditional merges."""

from .model_serialization import resource_dict

from .orm_tools import sync_call


def when_loaded(row, fields):
    from sqlalchemy import inspect
    if not isinstance(fields, (list, tuple)) or len(fields) > 100:
        raise ValueError("Invalid fields")
    unloaded = inspect(row).unloaded
    return resource_dict(row, fields=[k for k in fields if k not in unloaded])


def when(row, fields, condition):
    if type(condition) is not bool:
        raise ValueError("Expected boolean")
    return resource_dict(row, fields=fields) if condition else {}


def when_not_null(row, fields):
    return {k: v for k, v in resource_dict(row, fields=fields).items() if v is not None}


def computed(row, fields, functions):
    data = resource_dict(row, fields=fields)
    if not isinstance(functions, dict) or len(functions) > 32 or set(data).intersection(functions):
        raise ValueError("Invalid computed fields")
    return {**data, **{key: sync_call(fn, dict(data)) for key, fn in functions.items()}}


def merge_when(row, base, extra, condition):
    data = resource_dict(row, fields=base)
    added = when(row, extra, condition)
    if data.keys() & added.keys():
        raise ValueError("Duplicate field")
    return {**data, **added}
