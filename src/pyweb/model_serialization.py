"""Explicit, bounded serialization of loaded ORM model graphs."""
from collections.abc import Mapping
from sqlalchemy import inspect
from .database import Model

def resource_json(instance,*,fields,relations=None):
    """Serialize loaded resource graphs as strict JSON with lossless decimals."""
    import json
    from datetime import date,datetime,time
    from decimal import Decimal
    from uuid import UUID
    from enum import Enum
    def default(value):
        if isinstance(value,Decimal):
            if not value.is_finite():raise ValueError("Nonfinite decimal")
            return str(value)
        if isinstance(value,(datetime,date,time)):return value.isoformat()
        if isinstance(value,UUID):return str(value)
        if isinstance(value,Enum):return value.value
        raise TypeError("Unsupported resource value: "+type(value).__name__)
    raw=json.dumps(resource_dict(instance,fields=fields,relations=relations),default=default,allow_nan=False,ensure_ascii=False)
    raw.encode("utf-8")
    return raw

def resource_selection(model,fields,relations=None,*,_depth=0):
    """Validate a complete projection against mapper metadata before querying."""
    if _depth>5:raise ValueError("Resource depth exceeded")
    mapper=inspect(model)
    if not isinstance(fields,(tuple,list)) or len(fields)>100 or any(not isinstance(k,str) or k not in mapper.column_attrs for k in fields) or len(set(fields))!=len(fields):
        raise ValueError("Invalid field selection")
    if relations is None:return tuple(fields),None
    if not isinstance(relations,Mapping) or len(relations)>16:raise ValueError("Invalid relation selection")
    prepared={}
    for name,spec in relations.items():
        if not isinstance(name,str) or name not in mapper.relationships or name in fields:raise ValueError("Unknown or conflicting relationship")
        if not isinstance(spec,Mapping) or "fields" not in spec or set(spec)-{"fields","relations"}:raise ValueError("Invalid relationship resource specification")
        child_fields,child_relations=resource_selection(mapper.relationships[name].mapper.class_,spec["fields"],spec.get("relations"),_depth=_depth+1)
        prepared[name]={"fields":child_fields,"relations":child_relations}
    return tuple(fields),prepared

def resource_collection(instances,*,model,fields,relations=None,maximum_nodes=1000):
    """Apply one node budget across the entire response, not per root row."""
    if type(maximum_nodes) is not int or not 1<=maximum_nodes<=10000:raise ValueError("Invalid resource budget")
    fields,relations=resource_selection(model,fields,relations)
    remaining=[maximum_nodes]
    result=[]
    for row in instances:
        if not isinstance(row,model):
            raise ValueError("Resource row does not match declared model")
        result.append(_resource_dict(row,fields=fields,relations=relations,remaining=remaining))
    return result

def resource_dict(instance,*,fields,relations=None):
    fields,relations=resource_selection(type(instance),fields,relations)
    return _resource_dict(instance,fields=fields,relations=relations,remaining=[1000])

def _resource_dict(instance,*,fields,relations,remaining):
    def visit(row,selected,related,depth,ancestors):
        if not isinstance(row,Model) or depth>5 or remaining[0]<=0:
            raise ValueError("Invalid resource or serialization budget exceeded")
        state=inspect(row)
        identity=id(row)
        if identity in ancestors:raise ValueError("Cyclic resource graph")
        ancestors=ancestors | {identity}
        remaining[0]-=1
        if not isinstance(selected,(tuple,list)) or len(selected)>100 or any(not isinstance(k,str) for k in selected) or len(set(selected))!=len(selected):
            raise ValueError("Invalid field selection")
        if not set(selected)<=set(state.mapper.column_attrs.keys()):
            raise ValueError("Unknown mapped field")
        hidden=set(getattr(row,"__hidden__",())) | {"password_hash","digest","secret"}
        visible=set(selected)-hidden
        if visible & state.unloaded:raise ValueError("Resource field is not loaded")
        result=row.to_dict(include=selected,loaded_only=True)
        if related is None:return result
        if not isinstance(related,Mapping) or len(related)>16:raise ValueError("Invalid relation selection")
        for name,spec in related.items():
            if not isinstance(name,str) or name not in state.mapper.relationships or name in result:
                raise ValueError("Unknown or conflicting relationship")
            if name in hidden:continue
            if name in state.unloaded:raise ValueError("Resource relationship is not loaded")
            if not isinstance(spec,Mapping) or "fields" not in spec or set(spec)-{"fields","relations"}:
                raise ValueError("Invalid relationship resource specification")
            value=state.attrs[name].loaded_value
            def child(obj):
                return visit(obj,spec["fields"],spec.get("relations"),depth+1,ancestors)
            if state.mapper.relationships[name].uselist:
                if isinstance(value,Mapping):raise ValueError("Mapped collections require explicit projection")
                result[name]=[child(obj) for obj in value]
            else:result[name]=None if value is None else child(value)
        return result
    return visit(instance,fields,relations,0,set())
