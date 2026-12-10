from sqlalchemy import inspect
from sqlalchemy.orm import load_only
def selected_columns(query,names):
    names=tuple(names)
    mapper=inspect(query.model)
    if not names or not set(names)<=set(mapper.column_attrs.keys()):raise ValueError("Unknown mapped columns")
    return query._new(query.statement.options(load_only(*(getattr(query.model,n) for n in names),raiseload=True)))
