"""Select a bounded set of mapped ORM columns with deferred-load protection."""
from itertools import islice
from sqlalchemy import inspect
from sqlalchemy.orm import load_only

def selected_columns(query,names,*,maximum=128):
    if type(maximum) is not int or not 1<=maximum<=1024:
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
    return query._new(query.statement.options(load_only(*(getattr(query.model,n) for n in names),raiseload=True)))
