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
