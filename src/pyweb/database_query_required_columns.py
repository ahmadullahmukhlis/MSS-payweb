"""Select a bounded set of mapped ORM columns with deferred-load protection."""
from itertools import islice
from sqlalchemy import inspect
from sqlalchemy.orm import load_only

def selected_columns(query,names,*,maximum=128,raiseload=True):
    if type(raiseload) is not bool or type(maximum) is not int or not 1<=maximum<=1024:
        raise ValueError("Invalid column budget")
    if isinstance(names,(str,bytes)):
        raise ValueError("Expected column iterable")
    try:
        names=tuple(islice(names,maximum+1))
    except TypeError as exc:
        raise ValueError("Expected column iterable") from exc
    mapper=inspect(query.model)
    if (not 1<=len(names)<=maximum or
        any(not isinstance(name,str) or not name for name in names) or
        len(set(names))!=len(names) or not set(names)<=set(mapper.column_attrs.keys())):
        raise ValueError("Unknown, duplicate or excessive mapped columns")
    return query._new(query.statement.options(load_only(*(getattr(query.model,n) for n in names),raiseload=raiseload)))

def mapped_column_names(query):
    return tuple(inspect(query.model).column_attrs.keys())

def validate_selection(query,names):
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100 or any(not isinstance(n,str) for n in names) or len(set(names))!=len(names) or not set(names)<=set(mapped_column_names(query)):raise ValueError("Invalid column selection")
    return tuple(names)

def select_columns(query,names):
    return selected_columns(query,validate_selection(query,names))

def exclude_columns(query,names):
    excluded=set(validate_selection(query,names))
    return select_columns(query,[n for n in mapped_column_names(query) if n not in excluded])

def unknown_columns(query,names):
    return tuple(dict.fromkeys(n for n in names if n not in mapped_column_names(query)))

def selection_report(query,names):
    selected=validate_selection(query,names)
    return {"selected":selected,"omitted":tuple(n for n in mapped_column_names(query) if n not in selected)}

def require_selected(query,names,required):
    selection=validate_selection(query,names)
    if not set(required)<=set(selection):raise ValueError("Required columns missing")
    return select_columns(query,selection)

def merge_selection(query,*groups):
    names=tuple(dict.fromkeys(n for group in groups for n in validate_selection(query,group)))
    return validate_selection(query,names)

def select_groups(query,*groups):
    return select_columns(query,merge_selection(query,*groups))

def select_allowed(query,names,allowed):
    selection=validate_selection(query,names)
    if not set(selection)<=set(validate_selection(query,allowed)):raise ValueError("Column selection outside allowlist")
    return select_columns(query,selection)
