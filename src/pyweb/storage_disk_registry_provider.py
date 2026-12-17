from .core import ServiceProvider
class StorageDisks:
    def __init__(self,disks,*,default="local"):
        self.disks=dict(disks)
        if default not in self.disks:raise ValueError("Default disk missing")
        if any(not isinstance(n,str) or not n.isidentifier() for n in self.disks):raise ValueError("Invalid disk name")
        self.default=default
    def disk(self,name=None):return self.disks[self.default if name is None else name]

    def names(self):
        return tuple(sorted(self.disks))

    def has(self,name):
        return isinstance(name,str) and name in self.disks

    def default_name(self):
        return self.default

    def with_default(self,name):
        return StorageDisks(self.disks,default=name)

    def with_disk(self,name,disk):
        if name in self.disks:raise ValueError("Disk already exists")
        return StorageDisks({**self.disks,name:disk},default=self.default)

    def without_disk(self,name):
        if name==self.default:raise ValueError("Cannot remove default disk")
        if name not in self.disks:raise KeyError(name)
        return StorageDisks({k:v for k,v in self.disks.items() if k!=name},default=self.default)

    def capabilities(self,name=None):
        disk=self.disk(name)
        return tuple(op for op in ("get","put","delete","open_read","put_stream","files","metadata") if callable(getattr(disk,op,None)))

    def supports(self,name,*operations):
        return set(operations)<=set(self.capabilities(name))

    def select_capable(self,*operations):
        return tuple(name for name in self.names() if self.supports(name,*operations))

    def require_capabilities(self,name,*operations):
        if not self.supports(name,*operations):raise ValueError("Disk lacks required capabilities")
        return self.disk(name)

class StorageProvider(ServiceProvider):
    def __init__(self,disks,*,default="local"):self.registry=StorageDisks(disks,default=default)
    def register(self,container):container.instance(StorageDisks,self.registry)
