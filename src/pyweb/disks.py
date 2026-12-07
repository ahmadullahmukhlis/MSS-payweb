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
