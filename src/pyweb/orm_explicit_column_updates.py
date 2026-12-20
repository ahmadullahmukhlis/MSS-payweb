from sqlalchemy import inspect
from itertools import islice

def apply_patch(instance,values,*,allowed,nullable=(),immutable=()):
    if not isinstance(values,dict):raise TypeError("Expected mapping")
    if len(values)>1000:raise ValueError("Too many patch fields")
    mapper=inspect(type(instance))
    columns={p.key:p.columns for p in mapper.column_attrs}
    def fields(items):
        if isinstance(items,(str,bytes)):raise ValueError("Expected field inventory")
        raw=tuple(islice(items,1001))
        if len(raw)>1000 or any(not isinstance(n,str) or not n for n in raw):raise ValueError("Invalid field inventory")
        return set(raw)
    permitted,nullable,immutable=fields(allowed),fields(nullable),fields(immutable)
    if not permitted<=columns.keys() or not nullable<=permitted or not immutable<=columns.keys():raise ValueError("Invalid patch policy")
    if set(values)-permitted or set(values)&immutable:raise ValueError("Unapproved fields")
    for name,value in values.items():
        mapped=columns.get(name,())
        if len(mapped)!=1 or mapped[0].primary_key:raise ValueError("Field is not patchable")
        if value is None and (name not in nullable or not mapped[0].nullable):raise ValueError("Field cannot be cleared")
    for name,value in values.items():setattr(instance,name,value)
    return instance
