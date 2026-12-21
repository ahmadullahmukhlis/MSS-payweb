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
