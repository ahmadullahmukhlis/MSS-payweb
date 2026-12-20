from sqlalchemy import inspect
from itertools import islice
from collections.abc import Mapping

def validate_attributes(model,values,*,allowed,required=(),validators=None):
    from .orm_tools import sync_call
    mapper=inspect(model)
    def fields(items):
        if isinstance(items,(str,bytes)):raise ValueError("Invalid field policy")
        rows=tuple(islice(items,1001))
        if len(rows)>1000 or any(not isinstance(n,str) or not n for n in rows):raise ValueError("Invalid field policy")
        return set(rows)
    permitted,mandatory=fields(allowed),fields(required)
    if not mandatory<=permitted or not permitted<=set(mapper.column_attrs.keys()):raise ValueError("Invalid field policy")
    validators={} if validators is None else validators
    if not isinstance(validators,Mapping) or not set(validators)<=permitted or any(not callable(v) for v in validators.values()):raise ValueError("Invalid validators")
    if not isinstance(values,dict) or not set(values)<=permitted or not mandatory<=set(values):raise ValueError("Invalid attributes")
    for key,value in values.items():
        columns=mapper.column_attrs[key].columns
        if len(columns)!=1:raise ValueError("Unsupported mapped field")
        if value is None and not columns[0].nullable:raise ValueError("Null not permitted")
        if key in validators and sync_call(validators[key],value) is not True:raise ValueError("Attribute rejected: "+key)
    return dict(values)
