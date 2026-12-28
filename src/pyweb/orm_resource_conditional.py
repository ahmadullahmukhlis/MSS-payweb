"""Support loaded-only resource fields, conditional attributes, null suppression, computed fields and collision-safe conditional merges."""

from .model_serialization import resource_dict,resource_selection
from inspect import iscoroutinefunction
from copy import deepcopy

from .orm_tools import sync_call


def when_loaded(row, fields):
    from sqlalchemy import inspect
    fields,_=resource_selection(type(row),fields)
    unloaded = inspect(row).unloaded
    return resource_dict(row, fields=[k for k in fields if k not in unloaded])


def when(row, fields, condition):
    if type(condition) is not bool:
        raise ValueError("Expected boolean")
    fields,_=resource_selection(type(row),fields)
    return resource_dict(row, fields=fields) if condition else {}


def when_not_null(row, fields):
    return {k: v for k, v in resource_dict(row, fields=fields).items() if v is not None}


def computed(row, fields, functions):
    from sqlalchemy import inspect
    data=resource_dict(row,fields=fields)
    reserved=set(inspect(row).mapper.attrs.keys())|{"password_hash","digest","secret","password"}|set(getattr(row,"__hidden__",()))
    if not isinstance(functions,dict) or len(functions)>32 or any(not isinstance(key,str) or not key.isidentifier() or key in reserved or not callable(fn) or iscoroutinefunction(fn) or iscoroutinefunction(getattr(fn,"__call__",None)) for key,fn in functions.items()):
        raise ValueError("Invalid computed fields")
    prepared=tuple(functions.items())
    return {**data,**{key:sync_call(fn,deepcopy(data)) for key,fn in prepared}}


def merge_when(row, base, extra, condition):
    data = resource_dict(row, fields=base)
    added = when(row, extra, condition)
    if data.keys() & added.keys():
        raise ValueError("Duplicate field")
    return {**data, **added}

def when_relationship_loaded(row,name,*,fields,relations=None):
    """Serialize only an already-loaded relation without triggering implicit SQL."""
    from sqlalchemy import inspect
    _,spec=resource_selection(type(row),[],{name:{"fields":fields,"relations":relations}})
    if name in inspect(row).unloaded:return {}
    return resource_dict(row,fields=[],relations=spec)
