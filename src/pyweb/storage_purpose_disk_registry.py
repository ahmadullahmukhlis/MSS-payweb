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
