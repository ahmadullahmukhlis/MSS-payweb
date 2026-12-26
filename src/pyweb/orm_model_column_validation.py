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

def model_column_contract(model):
    result={}
    for attr in inspect(model).column_attrs:
        if len(attr.columns)!=1: continue
        c=attr.columns[0]
        try: kind=c.type.python_type
        except NotImplementedError: kind=None
        result[attr.key]={"nullable":bool(c.nullable),"primary":bool(c.primary_key),"type":kind,"length":getattr(c.type,"length",None)}
    return result

def model_writable_fields(model):
    return tuple(k for k,v in model_column_contract(model).items() if not v["primary"] and k not in set(getattr(model,"__hidden__",()))|{"password_hash","digest","secret"})

def model_require_field_types(model,values,*,allowed,required=()):
    rows=validate_attributes(model,values,allowed=allowed,required=required)
    contract=model_column_contract(model)
    for k,v in rows.items():
        t=contract[k]["type"]
        if v is not None and t is not None and type(v) is not t: raise ValueError("Attribute type mismatch")
        size=contract[k]["length"]
        if isinstance(v,(str,bytes)) and size is not None and len(v)>size: raise ValueError("Attribute length exceeded")
    return rows

def model_validate_writable(model,values,*,required=()):
    return model_require_field_types(model,values,allowed=model_writable_fields(model),required=required)

def model_validation_errors(model,values,*,allowed,required=()):
    if not isinstance(values,dict) or not isinstance(allowed,(list,tuple)) or not isinstance(required,(list,tuple)): raise ValueError("Invalid policy")
    contract=model_column_contract(model)
    if not set(required)<=set(allowed) or not set(allowed)<=contract.keys(): raise ValueError("Invalid policy")
    errors={k:"required" for k in required if k not in values}
    for k,v in values.items():
        if k not in allowed: errors[k]="unknown";continue
        try: model_require_field_types(model,{k:v},allowed=[k])
        except (ValueError,TypeError): errors[k]="invalid"
    return errors

def model_validate_batch(model,rows,*,allowed,required=(),maximum=100):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid budget")
    def freeze(items):
        if isinstance(items,(str,bytes)):raise ValueError("Invalid field policy")
        fields=tuple(islice(items,1001))
        if len(fields)>1000 or any(not isinstance(k,str) or not k for k in fields):raise ValueError("Invalid field policy")
        return fields
    allowed,required=freeze(allowed),freeze(required)
    if not set(required)<=set(allowed) or not set(allowed)<=set(inspect(model).column_attrs.keys()):raise ValueError("Invalid field policy")
    rows=tuple(islice(rows,maximum+1))
    if len(rows)>maximum: raise ValueError("Batch too large")
    return tuple(model_require_field_types(model,v,allowed=allowed,required=required) for v in rows)

def model_validate_defaults(model,values,defaults,*,allowed,required=()):
    if not isinstance(values,dict) or not isinstance(defaults,dict): raise ValueError("Expected mappings")
    return model_require_field_types(model,{**defaults,**values},allowed=allowed,required=required)

def model_validate_transform(model,values,transforms,*,allowed,required=()):
    from .orm_tools import sync_call
    rows=validate_attributes(model,values,allowed=allowed,required=required)
    if not isinstance(transforms,dict) or not transforms.keys()<=rows.keys() or any(not callable(v) for v in transforms.values()): raise ValueError("Invalid transforms")
    return model_require_field_types(model,{k:sync_call(transforms[k],v) if k in transforms else v for k,v in rows.items()},allowed=allowed,required=required)

def model_validate_authorized(model,values,*,actor,authorize,allowed,required=()):
    from .orm_tools import sync_call
    from copy import deepcopy
    rows=model_require_field_types(model,values,allowed=allowed,required=required)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k,deepcopy(v)) is not True for k,v in rows.items()): raise PermissionError("Attribute denied")
    return rows

def model_validation_report(model,values,*,allowed,required=()):
    errors=model_validation_errors(model,values,allowed=allowed,required=required)
    return {"valid":not errors,"errors":errors,"fields":tuple(k for k in values if k in allowed and k not in errors)}


async def model_validate_async_authorized(model,values,*,actor,authorize,allowed,required=()):
    """Validate types before checking awaitable authorization callbacks."""
    from inspect import isawaitable
    from copy import deepcopy
    rows=model_require_field_types(model,values,allowed=allowed,required=required)
    if actor is None or not callable(authorize):
        raise PermissionError("Attribute denied")
    for key,value in rows.items():
        decision=authorize(actor,key,deepcopy(value))
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Attribute denied")
    return rows
