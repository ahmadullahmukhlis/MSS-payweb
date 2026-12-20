from .core import ServiceProvider
from collections.abc import Mapping
from types import MappingProxyType
from itertools import islice

class StorageDisks:
    def __init__(self,disks,*,default="local"):
        if not isinstance(disks,Mapping) or not 1<=len(disks)<=256:raise ValueError("Invalid disk inventory")
        copied=dict(disks)
        if not isinstance(default,str) or default not in copied:raise ValueError("Default disk missing")
        if any(not isinstance(n,str) or not n.isidentifier() or len(n)>128 for n in copied):raise ValueError("Invalid disk name")
        self.disks=MappingProxyType(copied)
        self.default=default
    def disk(self,name=None):return self.disks[self.default if name is None else name]
    def names(self):return tuple(sorted(self.disks))
    def subset(self,names,*,default=None):
        if isinstance(names,(str,bytes)):raise ValueError("Invalid disk selection")
        raw=tuple(islice(names,257))
        if not 1<=len(raw)<=256 or any(not isinstance(n,str) or n not in self.disks for n in raw):raise ValueError("Invalid disk selection")
        selected={n:self.disks[n] for n in raw}
        return StorageDisks(selected,default=self.default if default is None else default)

class StorageProvider(ServiceProvider):
    def __init__(self,disks,*,default="local"):self.registry=StorageDisks(disks,default=default)
    def register(self,container):container.instance(StorageDisks,self.registry)
