from itertools import islice
from sqlalchemy import inspect
from sqlalchemy.orm import load_only

def selected_columns(query,names,*,raiseload=True):
    if isinstance(names,(str,bytes)) or type(raiseload) is not bool:raise ValueError("Invalid column selection")
    names=tuple(islice(names,101))
    mapper=inspect(query.model)
    if not 1<=len(names)<=100 or any(not isinstance(n,str) or not n for n in names) or len(set(names))!=len(names) or not set(names)<=set(mapper.column_attrs.keys()):raise ValueError("Unknown or duplicate mapped columns")
    return query._new(query.statement.options(load_only(*(getattr(query.model,n) for n in names),raiseload=raiseload)))
