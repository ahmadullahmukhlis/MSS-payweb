"""Named storage disks, created lazily from trusted application configuration."""
import re
from threading import RLock
from .filesystem import Storage
from .s3_storage import S3Storage


class Disks:
    def __init__(self, *, default='local'):
        self._validate_name(default)
        self._default = default
        self._factories = {}
        self._instances = {}
        self._lock = RLock()

    @staticmethod
    def _validate_name(name):
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', name):
            raise ValueError('Invalid disk name')

    def register(self, name, factory):
        self._validate_name(name)
        if not callable(factory):
            raise TypeError('Expected disk factory')
        with self._lock:
            if name in self._factories:
                raise ValueError('Disk already registered')
            self._factories[name] = factory

    def local(self, name, root):
        self.register(name, lambda: Storage(root))

    def s3(self, name, bucket, **options):
        self.register(name, lambda: S3Storage(bucket, **options))

    def names(self):
        with self._lock:
            return tuple(sorted(self._factories))

    def disk(self, name=None):
        name = self._default if name is None else name
        self._validate_name(name)
        with self._lock:
            if name not in self._factories:
                raise KeyError(f'Unknown storage disk: {name}')
            if name not in self._instances:
                disk = self._factories[name]()
                if not all(callable(getattr(disk, method, None)) for method in ('put', 'get', 'delete')):
                    raise TypeError('Invalid storage disk')
                self._instances[name] = disk
            return self._instances[name]

    def default_name(self):
        with self._lock: return self._default

    def has(self,name):
        self._validate_name(name)
        with self._lock: return name in self._factories

    def resolved(self,name):
        self._validate_name(name)
        with self._lock: return name in self._instances

    def set_default(self,name):
        self._validate_name(name)
        with self._lock:
            if name not in self._factories: raise KeyError(name)
            self._default=name
        return self

    def register_if_missing(self,name,factory):
        self._validate_name(name)
        if not callable(factory): raise TypeError('Expected factory')
        with self._lock:
            if name in self._factories: return False
            self.register(name,factory)
            return True

    def forget(self,name):
        self._validate_name(name)
        with self._lock:
            if name not in self._instances: return False
            del self._instances[name]
            return True

    def unregister(self,name):
        self._validate_name(name)
        with self._lock:
            if name==self._default: raise ValueError('Cannot unregister the default disk')
            if name not in self._factories: return False
            self._factories.pop(name)
            self._instances.pop(name,None)
            return True

    def resolved_names(self):
        with self._lock: return tuple(sorted(self._instances))

    def unresolved_names(self):
        with self._lock: return tuple(sorted(set(self._factories)-set(self._instances)))

    def disk_many(self,names):
        if not isinstance(names,(tuple,list)) or len(names)>100 or len(set(names))!=len(names): raise ValueError('Invalid disk selection')
        with self._lock:
            for name in names:
                if not self.has(name): raise KeyError(name)
            return {name:self.disk(name) for name in names}

    def has_all(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100: raise ValueError('Invalid disk selection')
        return all(self.has(n) for n in names)

    def missing_names(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100: raise ValueError('Invalid disk selection')
        return tuple(dict.fromkeys(n for n in names if not self.has(n)))

    def catalog(self):
        with self._lock: return {n:{'resolved':n in self._instances,'default':n==self._default} for n in self.names()}

    def forget_many(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100 or len(set(names))!=len(names): raise ValueError('Invalid disk selection')
        for n in names: self._validate_name(n)
        with self._lock: return sum(self.forget(n) for n in names)

    def clear_resolved(self):
        with self._lock:
            count=len(self._instances);self._instances.clear();return count

    def count(self):
        return len(self.names())

    def default_registered(self):
        return self.has(self.default_name())

    def register_many(self,factories):
        if not isinstance(factories,dict) or not 1<=len(factories)<=100: raise ValueError('Invalid disk factories')
        for n,f in factories.items():
            self._validate_name(n)
            if not callable(f): raise TypeError('Expected disk factory')
        with self._lock:
            if set(factories)&self._factories.keys(): raise ValueError('Disk already registered')
            self._factories.update(factories)
        return len(factories)

    def require_methods(self,name,*methods):
        if not methods or any(not isinstance(m,str) or not m.isidentifier() or m.startswith('_') for m in methods): raise ValueError('Invalid methods')
        disk=self.disk(name)
        if not all(callable(getattr(disk,m,None)) for m in methods): raise TypeError('Unsupported disk capability')
        return disk

    def unregister_many(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100 or len(set(names))!=len(names): raise ValueError('Invalid disk selection')
        for n in names: self._validate_name(n)
        with self._lock:
            if self._default in names: raise ValueError('Cannot unregister default disk')
            return sum(self.unregister(n) for n in names)


    def replace_factory(self,name,factory):
        self._validate_name(name)
        if not callable(factory):
            raise TypeError("Expected disk factory")
        with self._lock:
            if name not in self._factories:
                raise KeyError(name)
            self._factories[name]=factory
            self._instances.pop(name,None)
        return self

    def alias(self,name,target):
        self._validate_name(name)
        self._validate_name(target)
        with self._lock:
            if target not in self._factories:
                raise KeyError(target)
            factory=self._factories[target]
            self.register(name,factory)
        return self

    def resolved_count(self):
        with self._lock:
            return len(self._instances)

    def unresolved_count(self):
        with self._lock:
            return len(self._factories)-len(self._instances)

    def require_names(self,names):
        if not isinstance(names,(list,tuple)) or len(names)>100 or len(set(names))!=len(names):
            raise ValueError("Invalid disk selection")
        with self._lock:
            missing=self.missing_names(names)
            if missing:
                raise KeyError("Unknown disk")
        return tuple(names)

    def warm(self,names):
        names=self.require_names(names)
        return {name:type(disk).__name__ for name,disk in self.disk_many(list(names)).items()}

    def capability_report(self,name,methods):
        if not isinstance(methods,(list,tuple)) or not 1<=len(methods)<=100 or any(not isinstance(m,str) or not m.isidentifier() or m.startswith("_") for m in methods) or len(set(methods))!=len(methods):
            raise ValueError("Invalid capabilities")
        disk=self.disk(name)
        return {m:callable(getattr(disk,m,None)) for m in methods}

    def supports(self,name,*methods):
        return all(self.capability_report(name,list(methods)).values())

    def require_default(self):
        return self.disk(self.default_name())

    def clone(self):
        with self._lock:
            result=Disks(default=self._default)
            result._factories=dict(self._factories)
        return result
