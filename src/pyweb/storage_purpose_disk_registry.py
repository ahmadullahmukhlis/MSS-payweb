"""Choose a configured disk by trusted application purpose, never by user paths."""
from .storage_disk_registry_provider import StorageDisks

class PurposeDisks:
    def __init__(self,registry,bindings,*,fallback=None):
        if not isinstance(registry,StorageDisks) or not isinstance(bindings,dict) or not 1<=len(bindings)<=100:
            raise ValueError("Invalid disk purpose policy")
        if any(not isinstance(k,str) or not k.isidentifier() or not isinstance(v,str) or v not in registry.disks for k,v in bindings.items()):
            raise ValueError("Invalid purpose mapping")
        if fallback is not None and (not isinstance(fallback,str) or fallback not in registry.disks):
            raise ValueError("Unknown fallback disk")
        self.registry=registry
        self.bindings=dict(bindings)
        self.fallback=fallback
    def name(self,purpose):
        if not isinstance(purpose,str) or not purpose.isidentifier():
            raise ValueError("Invalid purpose")
        name=self.bindings.get(purpose,self.fallback)
        if name is None:
            raise PermissionError("Storage purpose not configured")
        return name
    def disk(self,purpose):
        return self.registry.disk(self.name(purpose))

    def purposes(self):
        return tuple(self.bindings)

    def configured(self,purpose):
        return isinstance(purpose,str) and purpose in self.bindings

    def catalog(self):
        return dict(self.bindings)

    def fallback_name(self):
        return self.fallback

    def with_binding(self,purpose,disk):
        return PurposeDisks(self.registry,{**self.bindings,purpose:disk},fallback=self.fallback)

    def without_binding(self,purpose):
        return PurposeDisks(self.registry,{k:v for k,v in self.bindings.items() if k!=purpose},fallback=self.fallback)

    def with_fallback(self,disk):
        return PurposeDisks(self.registry,self.bindings,fallback=disk)

    def resolve_many(self,purposes):
        if not isinstance(purposes,(list,tuple)) or len(purposes)>100 or len(set(purposes))!=len(purposes): raise ValueError('Invalid purpose selection')
        return {purpose:self.name(purpose) for purpose in purposes}

    def purposes_for(self,disk):
        if disk not in self.registry.disks: raise KeyError(disk)
        return tuple(k for k,v in self.bindings.items() if v==disk)

    def strict(self):
        return self.with_fallback(None)

    def require_configured(self,purpose):
        if not self.configured(purpose): raise PermissionError("Purpose not explicitly configured")
        return self.bindings[purpose]

    def require_purposes(self,purposes):
        if not isinstance(purposes,(tuple,list)) or len(purposes)>100 or len(set(purposes))!=len(purposes): raise ValueError("Invalid purposes")
        return {p:self.require_configured(p) for p in purposes}

    def only_purposes(self,purposes):
        return PurposeDisks(self.registry,self.require_purposes(purposes),fallback=None)

    def with_bindings(self,bindings):
        if not isinstance(bindings,dict): raise TypeError("Expected mappings")
        return PurposeDisks(self.registry,{**self.bindings,**bindings},fallback=self.fallback)

    def replace_disk(self,before,after):
        if before not in self.registry.disks or after not in self.registry.disks: raise KeyError("Unknown disk")
        return PurposeDisks(self.registry,{k:after if v==before else v for k,v in self.bindings.items()},fallback=after if self.fallback==before else self.fallback)

    def authorized_disk(self,purpose,*,actor,authorize):
        from .orm_tools import sync_call
        name=self.require_configured(purpose)
        if actor is None or not callable(authorize) or sync_call(authorize,actor,purpose,name) is not True: raise PermissionError("Disk access denied")
        return self.registry.disk(name)

    def authorized_names(self,purposes,*,actor,authorize):
        from .orm_tools import sync_call
        names=self.require_purposes(purposes)
        if actor is None or not callable(authorize) or any(sync_call(authorize,actor,p,d) is not True for p,d in names.items()): raise PermissionError("Disk access denied")
        return names

    def grouped_purposes(self):
        return {d:self.purposes_for(d) for d in dict.fromkeys(self.bindings.values())}

    def policy_changes(self,other):
        if not isinstance(other,PurposeDisks): raise TypeError("Expected policy")
        a,b=self.bindings,other.bindings
        return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k]),"fallback_changed":self.fallback!=other.fallback}

    def require_distinct_disks(self,purposes):
        values=self.require_purposes(purposes)
        if len(set(values.values()))!=len(values): raise ValueError("Purposes share a disk")
        return values
