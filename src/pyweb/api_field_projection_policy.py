from itertools import islice
from collections.abc import Mapping
def _fields(values,limit):
    if isinstance(values,(str,bytes)):raise ValueError("Expected field selection")
    raw=tuple(islice(values,limit+1))
    if len(raw)>limit or any(not isinstance(v,str) or not 1<=len(v)<=200 for v in raw):raise ValueError("Invalid fields")
    return tuple(dict.fromkeys(raw))
def project(record,requested,*,allowed,required=(),strict=False):
    if not isinstance(record,Mapping) or type(strict) is not bool:raise ValueError("Invalid projection policy")
    allowed=frozenset(_fields(allowed,1000))
    required=_fields(required,100)
    requested=_fields(requested,100)
    if not set(required)<=allowed or not set(requested)<=allowed:raise ValueError("Invalid projection")
    fields=tuple(dict.fromkeys((*required,*requested)))
    if strict and any(name not in record for name in fields):raise ValueError("Missing projection field")
    return {name:record[name] for name in fields if name in record}

def projection_fields(requested,*,allowed,required=()):
    allowed=frozenset(_fields(allowed,1000))
    fields=tuple(dict.fromkeys((*_fields(required,100),*_fields(requested,100))))
    if not set(fields)<=allowed: raise ValueError("Invalid projection")
    return fields

def projection_missing(record,requested,*,allowed,required=()):
    if not isinstance(record,Mapping): raise TypeError("Expected mapping")
    return tuple(k for k in projection_fields(requested,allowed=allowed,required=required) if k not in record)

def projection_schema(*,allowed,required=()):
    allowed=_fields(allowed,1000)
    required=projection_fields((),allowed=allowed,required=required)
    return {"allowed":allowed,"required":required}

def projection_apply(record,requested,schema,*,strict=False):
    if not isinstance(schema,dict) or set(schema)!={"allowed","required"}: raise ValueError("Invalid schema")
    return project(record,requested,strict=strict,**schema)

def projection_collection(records,requested,*,allowed,required=(),strict=False,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid row budget")
    fields=projection_fields(requested,allowed=allowed,required=required)
    rows=tuple(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError("Row budget exceeded")
    return [project(row,fields,allowed=fields,strict=strict) for row in rows]

def projection_authorized(record,requested,*,allowed,required=(),actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize): raise PermissionError("Authorization required")
    fields=projection_fields(requested,allowed=allowed,required=required)
    if any(sync_call(authorize,actor,k) is not True for k in fields): raise PermissionError("Projection denied")
    return project(record,fields,allowed=fields,strict=True)

def projection_report(record,requested,*,allowed,required=()):
    fields=projection_fields(requested,allowed=allowed,required=required)
    result=project(record,fields,allowed=fields)
    return {"selected":fields,"present":tuple(result),"missing":tuple(k for k in fields if k not in result)}

def projection_intersection(left,right):
    a=projection_schema(**left);b=projection_schema(**right)
    allowed=tuple(k for k in a["allowed"] if k in b["allowed"])
    return projection_schema(allowed=allowed,required=tuple(dict.fromkeys((*a["required"],*b["required"]))))

def projection_exclude(schema,fields):
    schema=projection_schema(**schema);fields=_fields(fields,1000)
    if set(fields)&set(schema["required"]): raise ValueError("Cannot exclude required fields")
    return projection_schema(allowed=tuple(k for k in schema["allowed"] if k not in fields),required=schema["required"])

def projection_serializer(schema,requested,*,strict=True):
    schema=projection_schema(**schema)
    fields=projection_fields(requested,**schema)
    def serialize(record): return project(record,fields,allowed=fields,strict=strict)
    return serialize
