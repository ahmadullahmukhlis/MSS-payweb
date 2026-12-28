from .core import ServiceProvider
from collections.abc import Mapping
from itertools import islice
from types import MappingProxyType

def _service_key(key):
    try:hash(key)
    except TypeError:raise ValueError("Invalid service key") from None
    if key is None or isinstance(key,str) and not key.strip():raise ValueError("Invalid service key")
    return key

def _contract_keys(keys,requirements):
    if not isinstance(keys,(list,tuple)) or len(keys)>1000:raise ValueError("Invalid selection")
    keys=tuple(_service_key(k) for k in keys)
    if len(set(keys))!=len(keys) or not set(keys)<=requirements.keys():raise ValueError("Invalid selection")
    return keys


class ServiceContract(ServiceProvider):
    def __init__(self,requirements):
        if isinstance(requirements,(str,bytes)):raise TypeError("Expected service mapping or pairs")
        rows=tuple(islice(requirements.items() if isinstance(requirements,Mapping) else iter(requirements),1001))
        if len(rows)>1000:raise ValueError("Contract exceeds budget")
        result={}
        for key,kind in rows:
            _service_key(key)
            if key in result:raise ValueError("Duplicate service key")
            if not isinstance(kind,type):raise TypeError("Expected service types")
            result[key]=kind
        self.requirements=MappingProxyType(result)
    def boot(self,app):
        self.resolve_services(app)

    def keys(self):
        return tuple(self.requirements)

    def merge(self,other):
        if not isinstance(other,ServiceContract): raise TypeError("Expected service contract")
        if any(self.requirements[k] is not v for k,v in other.requirements.items() if k in self.requirements): raise ValueError("Conflicting service types")
        return ServiceContract({**self.requirements,**other.requirements})

    def select(self,keys):
        return ServiceContract({k:self.requirements[k] for k in _contract_keys(keys,self.requirements)})

    def without(self,keys):
        excluded=set(_contract_keys(keys,self.requirements))
        return ServiceContract({k:v for k,v in self.requirements.items() if k not in excluded})

    def binding_report(self,app):
        return {k:{"bound":app.container.bound(k),"expected":t.__name__} for k,t in self.requirements.items()}

    def missing_bindings(self,app):
        return tuple(k for k in self.requirements if not app.container.bound(k))

    def require_bindings(self,app):
        missing=self.missing_bindings(app)
        if missing: raise RuntimeError("Missing service bindings")
        return self

    def resolve_services(self,app):
        self.require_bindings(app)
        values={}
        for k,t in self.requirements.items():
            value=app.container.resolve(k)
            if not isinstance(value,t):raise TypeError("Service contract mismatch: "+str(k))
            values[k]=value
        return values

    def check_types(self,values):
        if not isinstance(values,dict): raise TypeError("Expected service mapping")
        return {k: k in values and isinstance(values[k],t) for k,t in self.requirements.items()}

    def contract_diff(self,other):
        if not isinstance(other,ServiceContract): raise TypeError("Expected contract")
        a,b=self.requirements,other.requirements
        return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k] is not b[k])}

    def contract_types(self):
        return dict(self.requirements)

    def contract_require_keys(self,keys):
        return self.select(keys)

    def contract_with(self,key,kind):
        if not isinstance(kind,type):raise TypeError('Expected service type')
        return self.merge(ServiceContract({key:kind}))

    def contract_missing_values(self,values):
        if not isinstance(values,dict):raise TypeError('Expected service mapping')
        return tuple(k for k in self.requirements if k not in values)

    def contract_invalid_values(self,values):
        if not isinstance(values,dict):raise TypeError('Expected service mapping')
        return tuple(k for k,t in self.requirements.items() if k in values and not isinstance(values[k],t))

    def contract_require_values(self,values):
        if self.contract_missing_values(values) or self.contract_invalid_values(values):raise TypeError('Service contract mismatch')
        return {k:values[k] for k in self.requirements}

    def contract_readiness(self,app):
        rows={}
        for k,t in self.requirements.items():
            if not app.container.bound(k):rows[k]='missing';continue
            try:value=app.container.resolve(k)
            except Exception:rows[k]='resolution-failed';continue
            rows[k]='ready' if isinstance(value,t) else 'type-mismatch'
        return rows

    def contract_require_ready(self,app):
        report=self.contract_readiness(app)
        if any(v!='ready' for v in report.values()):raise RuntimeError('Service contract is not ready')
        return report

    def contract_execute(self,app,callback):
        from .orm_tools import sync_call
        if not callable(callback):raise TypeError('Callback required')
        return sync_call(callback,self.resolve_services(app))

    def contract_dependency(self,key,resolve_app):
        from fastapi import Depends,HTTPException
        if key not in self.requirements or not callable(resolve_app):raise ValueError('Invalid dependency')
        kind=self.requirements[key]
        def dependency(app=Depends(resolve_app)):
            try:
                if not app.container.bound(key):raise KeyError(key)
                value=app.container.resolve(key)
                if not isinstance(value,kind):raise TypeError("Service contract mismatch")
            except Exception:raise HTTPException(503,'Service unavailable',headers={"Cache-Control":"no-store"}) from None
            return value
        return dependency
