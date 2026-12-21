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

    def count(self):
        return len(self.disks)

    def catalog(self):
        return {n:{'default':n==self.default,'capabilities':self.capabilities(n)} for n in self.names()}

    def disk_many(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>256 or any(not self.has(n) for n in names) or len(set(names))!=len(names): raise ValueError('Invalid disk selection')
        return {n:self.disk(n) for n in names}

    def replace_disk(self,name,disk):
        if not self.has(name): raise KeyError(name)
        return StorageDisks({**self.disks,name:disk},default=self.default)

    def with_disks(self,disks):
        if not isinstance(disks,Mapping) or set(disks)&self.disks.keys(): raise ValueError('Duplicate or invalid disks')
        return StorageDisks({**self.disks,**disks},default=self.default)

    def without_disks(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>256 or any(not self.has(n) for n in names) or self.default in names: raise ValueError('Invalid removal')
        return StorageDisks({k:v for k,v in self.disks.items() if k not in names},default=self.default)

    def missing_capabilities(self,name,*operations):
        return tuple(op for op in dict.fromkeys(operations) if op not in self.capabilities(name))

    def first_capable(self,*operations):
        names=(self.default,*[n for n in self.names() if n!=self.default])
        for n in names:
            if self.supports(n,*operations): return self.disk(n)
        raise LookupError('No capable disk')

    def merge(self,other):
        if not isinstance(other,StorageDisks): raise TypeError('Expected StorageDisks')
        return self.with_disks(other.disks)

    def capability_matrix(self,*operations):
        if not operations or any(not isinstance(op,str) or not op for op in operations): raise ValueError('Invalid capabilities')
        return {n:{op:op in self.capabilities(n) for op in operations} for n in self.names()}

class StorageProvider(ServiceProvider):
    def __init__(self,disks,*,default="local"):self.registry=StorageDisks(disks,default=default)
    def register(self,container):container.instance(StorageDisks,self.registry)

