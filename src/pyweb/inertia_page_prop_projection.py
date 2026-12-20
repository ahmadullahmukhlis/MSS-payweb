from collections.abc import Mapping
from itertools import islice
from .inertia import key
def project_props(record,fields,*,optional=(),maximum=128):
    if not isinstance(record,Mapping): raise TypeError("Mapping required")
    if type(maximum) is not int or not 1<=maximum<=1024 or isinstance(fields,(str,bytes)) or isinstance(optional,(str,bytes)): raise ValueError("Invalid projection")
    names=tuple(islice(fields,maximum+1))
    extras=tuple(islice(optional,maximum+1))
    if len(names)+len(extras)>maximum or any(not key(n) for n in names+extras) or len(set(names+extras))!=len(names)+len(extras): raise ValueError("Invalid projection")
    return {**{name:record[name] for name in names},**{name:record[name] for name in extras if name in record}}

def validate_fields(fields):
    from itertools import islice
    if isinstance(fields,(str,bytes)):raise ValueError("Expected fields")
    names=tuple(islice(fields,101))
    if not 1<=len(names)<=100 or any(not key(n) for n in names) or len(set(names))!=len(names):raise ValueError("Invalid fields")
    return names

def missing_fields(record,fields):
    if not isinstance(record,Mapping):raise TypeError("Mapping required")
    return tuple(n for n in validate_fields(fields) if n not in record)

def checked_projection(record,fields):
    names=validate_fields(fields)
    if missing_fields(record,names):raise ValueError("Missing projected fields")
    return project_props(record,names)

def optional_projection(record,fields,*,default=None):
    if not isinstance(record,Mapping):raise TypeError("Mapping required")
    return {n:record.get(n,default) for n in validate_fields(fields)}

def rename_projection(record,aliases):
    if not isinstance(aliases,dict):raise ValueError("Invalid aliases")
    validate_fields(aliases);validate_fields(aliases.values())
    return {aliases[n]:v for n,v in checked_projection(record,aliases).items()}

def project_records(records,fields,*,limit=1000):
    from itertools import islice
    names=validate_fields(fields)
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid record limit")
    rows=tuple(islice(records,limit+1))
    if len(rows)>limit:raise ValueError("Too many records")
    return [checked_projection(row,names) for row in rows]

def projection_report(record,fields):
    names=validate_fields(fields)
    return {"fields":names,"missing":missing_fields(record,names),"excluded_count":len(record.keys()-set(names))}

def merge_projections(*projections):
    result={}
    for row in projections:
        if not isinstance(row,Mapping) or any(not key(n) for n in row) or result.keys()&row.keys():raise ValueError("Invalid projection merge")
        result.update(row)
        if len(result)>100:raise ValueError("Projection budget exceeded")
    return result

def project_groups(record,groups):
    if not isinstance(groups,dict) or not 1<=len(groups)<=32 or any(not key(g) for g in groups):raise ValueError("Invalid groups")
    return {g:checked_projection(record,names) for g,names in groups.items()}

def projection_json(record,fields,*,max_bytes=65536):
    import json
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid byte budget")
    raw=json.dumps(checked_projection(record,fields),allow_nan=False,ensure_ascii=False,separators=(",",":"))
    if len(raw.encode("utf-8"))>max_bytes:raise ValueError("Projection exceeds budget")
    return raw


def project_with_defaults(record,required,defaults,*,maximum=128):
    if not isinstance(defaults,Mapping) or type(maximum) is not int or not 1<=maximum<=1024 or len(defaults)>maximum:raise ValueError("Invalid defaults")
    from copy import deepcopy
    projected=project_props(record,required,optional=tuple(defaults),maximum=maximum)
    for name,value in defaults.items():
        if name not in projected:projected[name]=deepcopy(value)
    return projected
