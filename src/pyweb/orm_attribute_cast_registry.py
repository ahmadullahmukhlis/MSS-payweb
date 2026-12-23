from collections.abc import Mapping

class CastRegistry:
    def __init__(self, casts):
        if not isinstance(casts,Mapping) or any(not isinstance(k,str) or not callable(v) for k,v in casts.items()):
            raise ValueError("Invalid casts")
        self._casts=dict(casts)
    def cast(self,attributes):
        if not isinstance(attributes,Mapping): raise TypeError("Expected mapping")
        return {k:self._casts[k](v) if k in self._casts and v is not None else v for k,v in attributes.items()}
    def fields(self):
        return tuple(self._casts)

    def cast_value(self,field,value):
        from .orm_tools import sync_call
        if field not in self._casts: raise KeyError(field)
        return None if value is None else sync_call(self._casts[field],value)

    def cast_required(self,attributes,fields):
        if not isinstance(attributes,Mapping) or not isinstance(fields,(list,tuple)) or len(set(fields))!=len(fields) or not set(fields)<=self._casts.keys() or not set(fields)<=attributes.keys(): raise ValueError("Missing cast fields")
        return {k:self.cast_value(k,attributes[k]) for k in fields}

    def cast_strict(self,attributes):
        if not isinstance(attributes,Mapping) or not attributes.keys()<=self._casts.keys(): raise ValueError("Unregistered cast fields")
        return {k:self.cast_value(k,v) for k,v in attributes.items()}

    def with_cast(self,field,callback):
        return CastRegistry({**self._casts,field:callback})

    def without_cast(self,field):
        return CastRegistry({k:v for k,v in self._casts.items() if k!=field})

    def select_casts(self,fields):
        if not isinstance(fields,(list,tuple)) or len(set(fields))!=len(fields) or not set(fields)<=self._casts.keys(): raise ValueError("Invalid fields")
        return CastRegistry({k:self._casts[k] for k in fields})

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
        rows=tuple(islice(rows,maximum+1))
        if len(rows)>maximum: raise ValueError("Cast budget exceeded")
        return tuple(self.cast_strict(row) for row in rows)

    def cast_type_contract(self,attributes,types):
        if not isinstance(types,Mapping) or any(not isinstance(t,type) for t in types.values()): raise ValueError("Invalid types")
        result=self.cast_required(attributes,list(types))
        if any(type(result[k]) is not t for k,t in types.items()): raise TypeError("Cast type mismatch")
        return result
