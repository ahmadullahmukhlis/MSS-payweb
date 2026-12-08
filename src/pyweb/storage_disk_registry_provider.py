from .core import ServiceProvider
class StorageDisks:
    def __init__(self,disks,*,default="local"):
        self.disks=dict(disks)
        if default not in self.disks:raise ValueError("Default disk missing")
        if any(not isinstance(n,str) or not n.isidentifier() for n in self.disks):raise ValueError("Invalid disk name")
        self.default=default
    def disk(self,name=None):return self.disks[self.default if name is None else name]
class StorageProvider(ServiceProvider):
    def __init__(self,disks,*,default="local"):self.registry=StorageDisks(disks,default=default)
    def register(self,container):container.instance(StorageDisks,self.registry)
