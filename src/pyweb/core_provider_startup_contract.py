from .core import ServiceProvider

class ServiceContract(ServiceProvider):
    def __init__(self,requirements):
        self.requirements=dict(requirements)
        if not all(isinstance(kind,type) for kind in self.requirements.values()):raise TypeError("Expected service types")
    def boot(self,app):
        for key,kind in self.requirements.items():
            service=app.container.resolve(key)
            if not isinstance(service,kind):raise TypeError("Service contract mismatch: "+str(key))

    def keys(self):
        return tuple(self.requirements)

    def merge(self,other):
        if not isinstance(other,ServiceContract): raise TypeError("Expected service contract")
        if any(self.requirements[k] is not v for k,v in other.requirements.items() if k in self.requirements): raise ValueError("Conflicting service types")
        return ServiceContract({**self.requirements,**other.requirements})

    def select(self,keys):
        if not isinstance(keys,(list,tuple)) or len(set(keys))!=len(keys) or not set(keys)<=self.requirements.keys(): raise ValueError("Invalid selection")
        return ServiceContract({k:self.requirements[k] for k in keys})

    def without(self,keys):
        return ServiceContract({k:v for k,v in self.requirements.items() if k not in keys})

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
        values={k:app.container.resolve(k) for k in self.requirements}
        if any(not isinstance(values[k],t) for k,t in self.requirements.items()): raise TypeError("Service contract mismatch")
        return values

    def check_types(self,values):
        if not isinstance(values,dict): raise TypeError("Expected service mapping")
        return {k: k in values and isinstance(values[k],t) for k,t in self.requirements.items()}

    def contract_diff(self,other):
        if not isinstance(other,ServiceContract): raise TypeError("Expected contract")
        a,b=self.requirements,other.requirements
        return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k] is not b[k])}
