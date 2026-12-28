from collections.abc import Mapping
from types import MappingProxyType
from .orm_tools import sync_call
from itertools import islice

def _attribute_rows(attributes):
    if not isinstance(attributes,Mapping) or len(attributes)>1000 or any(not isinstance(k,str) or not 1<=len(k)<=128 for k in attributes):raise ValueError("Invalid attribute inventory")
    return dict(attributes)

def _selected(fields,available):
    if not isinstance(fields,(list,tuple)) or len(fields)>1000 or any(not isinstance(k,str) or k not in available for k in fields) or len(set(fields))!=len(fields):raise ValueError("Invalid cast fields")
    return tuple(fields)

class CastRegistry:
    def __init__(self, casts):
        if not isinstance(casts,Mapping) or len(casts)>1000 or any(not isinstance(k,str) or not k or len(k)>128 or not callable(v) for k,v in casts.items()):
            raise ValueError("Invalid casts")
        self._casts=MappingProxyType(dict(casts))
    def cast(self,attributes):
        if not isinstance(attributes,Mapping):raise TypeError("Expected mapping")
        return {k:self.cast_value(k,v) if k in self._casts else v for k,v in _attribute_rows(attributes).items()}
    def fields(self):
        return tuple(self._casts)

    def cast_value(self,field,value):
        from .orm_tools import sync_call
        if field not in self._casts: raise KeyError(field)
        return None if value is None else sync_call(self._casts[field],value)

    def cast_required(self,attributes,fields):
        rows=_attribute_rows(attributes);fields=_selected(fields,self._casts.keys())
        if not set(fields)<=rows.keys():raise ValueError("Missing cast fields")
        return {k:self.cast_value(k,rows[k]) for k in fields}

    def cast_strict(self,attributes):
        rows=_attribute_rows(attributes)
        if not rows.keys()<=self._casts.keys():raise ValueError("Unregistered cast fields")
        return {k:self.cast_value(k,v) for k,v in rows.items()}

    def with_cast(self,field,callback):
        return CastRegistry({**self._casts,field:callback})

    def without_cast(self,field):
        return CastRegistry({k:v for k,v in self._casts.items() if k!=field})

    def select_casts(self,fields):
        return CastRegistry({k:self._casts[k] for k in _selected(fields,self._casts.keys())})

    def compose_cast(self,field,*callbacks):
        from .orm_tools import sync_call
        if field not in self._casts or not 1<=len(callbacks)<=20 or any(not callable(v) for v in callbacks): raise ValueError("Invalid cast chain")
        original=self._casts[field]
        def cast(value):
            value=sync_call(original,value)
            for cb in callbacks: value=sync_call(cb,value)
            return value
        return self.with_cast(field,cast)

    def merge(self,other):
        if not isinstance(other,CastRegistry) or self._casts.keys()&other._casts.keys(): raise ValueError("Conflicting casts")
        return CastRegistry({**self._casts,**other._casts})

    def cast_batch(self,rows,*,maximum=1000):
        from itertools import islice
        if type(maximum) is not int or not 0<=maximum<=10000: raise ValueError("Invalid budget")
        if isinstance(rows,(str,bytes,Mapping)):raise ValueError("Invalid cast batch")
        try:rows=tuple(islice(iter(rows),maximum+1))
        except TypeError:raise ValueError("Invalid cast batch") from None
        if len(rows)>maximum: raise ValueError("Cast budget exceeded")
        prepared=[]
        for row in rows:
            if not isinstance(row,Mapping) or len(row)>1000 or not row.keys()<=self._casts.keys():
                raise ValueError('Unregistered cast fields')
            prepared.append(dict(row))
        return tuple(self.cast_strict(row) for row in prepared)

    def cast_type_contract(self,attributes,types):
        if not isinstance(types,Mapping) or any(not isinstance(t,type) for t in types.values()): raise ValueError("Invalid types")
        result=self.cast_required(attributes,list(types))
        if any(type(result[k]) is not t for k,t in types.items()): raise TypeError("Cast type mismatch")
        return result



class AttributeCasts:
    """Explicit paired inbound/outbound attribute conversions.

    Inbound converts external values to model values; outbound converts model
    values for presentation. Applications choose fields and apply the returned
    mapping themselves. This is not a transparent SQLAlchemy column type.
    """
    def __init__(self,inbound,outbound,*,nullable=()):
        self.inbound=CastRegistry(inbound)
        self.outbound=CastRegistry(outbound)
        fields=set(self.inbound.fields())
        if fields!=set(self.outbound.fields()):
            raise ValueError("Both cast directions must cover the same fields")
        if (not isinstance(nullable,(list,tuple,set,frozenset)) or len(nullable)>1000
                or any(not isinstance(k,str) or k not in fields for k in nullable)):
            raise ValueError("Invalid nullable fields")
        self.nullable=frozenset(nullable)

    def _convert(self,registry,attributes,*,required=()):
        if not isinstance(attributes,Mapping) or len(attributes)>1000:
            raise ValueError("Invalid attribute inventory")
        rows=dict(attributes)
        fields=set(registry.fields())
        if (not isinstance(required,(tuple,list)) or len(required)>1000
                or any(not isinstance(k,str) for k in required) or not set(required)<=rows.keys()
                or not rows.keys()<=fields):
            raise ValueError("Invalid cast fields")
        if any(value is None and key not in self.nullable for key,value in rows.items()):
            raise ValueError("Unexpected null attribute")
        result=registry.cast_strict(rows)
        if any(value is None and key not in self.nullable for key,value in result.items()):
            raise ValueError("Cast returned unexpected null")
        return result

    def decode(self,attributes,*,required=()):
        return self._convert(self.inbound,attributes,required=required)

    def encode(self,attributes,*,required=()):
        return self._convert(self.outbound,attributes,required=required)


    def require_roundtrip(self,attributes,*,required=()):
        """Decode and encode a snapshot, rejecting lossy external conversions."""
        from copy import deepcopy
        if not isinstance(attributes,Mapping):raise ValueError("Invalid attribute inventory")
        original=deepcopy(dict(attributes))
        decoded=self.decode(deepcopy(original),required=required)
        encoded=self.encode(deepcopy(decoded),required=required)
        if original.keys()!=encoded.keys() or any(type(original[k]) is not type(encoded[k]) or original[k]!=encoded[k] for k in original):
            raise ValueError("Attribute cast round trip mismatch")
        return decoded


async def decode_authorized_attributes(casts,attributes,*,actor,authorize,required=()):
    """Authorize a frozen external attribute inventory before synchronous casting."""
    from copy import deepcopy
    from inspect import isawaitable
    if not isinstance(casts,AttributeCasts) or not isinstance(attributes,Mapping) or len(attributes)>1000:
        raise ValueError("Invalid attribute inventory")
    rows=deepcopy(dict(attributes))
    if not isinstance(required,(list,tuple)) or len(required)>1000 or not set(required)<=rows.keys() or not rows.keys()<=set(casts.inbound.fields()):
        raise ValueError("Invalid cast fields")
    required=tuple(required)
    if actor is None or not callable(authorize):raise PermissionError("Attribute denied")
    for key in rows:
        decision=authorize(actor,key,deepcopy(rows[key]))
        if isawaitable(decision):decision=await decision
        if decision is not True:raise PermissionError("Attribute denied")
    return casts.decode(rows,required=required)

def decode_model_attributes(model,casts,attributes,*,actor,authorize,required=(),roundtrip=False):
    """Validate and authorize external model values before fillable assignment."""
    from copy import deepcopy
    from sqlalchemy import inspect
    from .database import Model
    if not isinstance(model,Model) or not isinstance(casts,AttributeCasts) or type(roundtrip) is not bool:raise ValueError("Invalid model cast policy")
    rows=deepcopy(_attribute_rows(attributes));state=inspect(model)
    allowed=set(getattr(model,"__fillable__",()))&set(state.mapper.column_attrs.keys())
    allowed-={state.mapper.get_property_by_column(c).key for c in state.mapper.primary_key}
    allowed-={"created_at","updated_at","deleted_at","password_hash","digest","secret"}
    allowed-=set(getattr(model,"__hidden__",()))
    if not rows.keys()<=allowed or not rows.keys()<=set(casts.inbound.fields()):raise ValueError("Unfillable model attributes")
    required=_selected(required,rows.keys())
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,key,deepcopy(value)) is not True for key,value in rows.items()):raise PermissionError("Attribute denied")
    decoded=casts.require_roundtrip(rows,required=required) if roundtrip else casts.decode(rows,required=required)
    return model.fill(decoded,allowed=allowed)

def encode_model_attributes(model,casts,fields,*,actor,authorize):
    from .model_serialization import resource_dict
    from sqlalchemy import inspect
    from .database import Model
    if not isinstance(model,Model) or not isinstance(casts,AttributeCasts):raise ValueError("Invalid model cast policy")
    selected=_selected(fields,set(casts.outbound.fields()))
    if not set(selected)<=set(inspect(model).mapper.column_attrs.keys()):raise ValueError("Unknown cast column")
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,key) is not True for key in selected):raise PermissionError("Attribute denied")
    return casts.encode(resource_dict(model,fields=selected))
