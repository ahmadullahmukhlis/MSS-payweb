from sqlalchemy import inspect

def apply_patch(instance,values,*,allowed,nullable=()):
    if not isinstance(values,dict):raise TypeError("Expected mapping")
    mapper=inspect(type(instance))
    columns={p.key:p.columns for p in mapper.column_attrs}
    permitted=set(allowed)
    if set(values)-permitted:raise ValueError("Unapproved fields")
    for name,value in values.items():
        mapped=columns.get(name,())
        if len(mapped)!=1 or mapped[0].primary_key:raise ValueError("Field is not patchable")
        if value is None and (name not in nullable or not mapped[0].nullable):raise ValueError("Field cannot be cleared")
    for name,value in values.items():setattr(instance,name,value)
    return instance
