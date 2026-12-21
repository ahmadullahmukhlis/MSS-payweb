"""Application JSON configuration, with an explicit on-disk snapshot."""
import copy
import json
import os
import re
import tempfile
from pathlib import Path


def _reject_constant(value):
    raise ValueError('Non-finite JSON values are not supported')


def _read(path):
    with path.open(encoding='utf-8') as stream:
        value = json.load(stream, parse_constant=_reject_constant)
    if not isinstance(value, dict):
        raise ValueError(f'Configuration must be an object: {path.name}')
    return value


class Config:
    def __init__(self, values):
        self._values = copy.deepcopy(values)

    @staticmethod
    def cache_path(root='.'):
        return Path(root) / 'bootstrap/cache/config.json'

    @classmethod
    def load(cls, root='.', *, cached=True):
        root = Path(root)
        cache = cls.cache_path(root)
        if cached and cache.exists():
            if cache.is_symlink():
                raise ValueError('Configuration cache must not be a symlink')
            return cls(_read(cache))
        values = {}
        for path in sorted((root / 'config').glob('*.json')):
            if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', path.stem):
                raise ValueError(f'Invalid configuration namespace: {path.name}')
            values[path.stem] = _read(path)
        return cls(values)

    def get(self, key, default=None):
        value = self._values
        for part in key.split('.'):
            if not isinstance(value, dict) or part not in value:
                return copy.deepcopy(default)
            value = value[part]
        return copy.deepcopy(value)

    def has(self,key):
        value=self._values
        for part in key.split('.'):
            if not isinstance(value,dict) or part not in value: return False
            value=value[part]
        return True

    def require(self,key):
        if not self.has(key): raise KeyError(key)
        return self.get(key)

    def get_many(self,keys):
        if isinstance(keys,str): raise TypeError('Expected keys')
        return {key:self.get(key) for key in keys}

    def has_all(self,keys):
        if isinstance(keys,str): raise TypeError('Expected keys')
        return all(self.has(key) for key in keys)

    def has_any(self,keys):
        if isinstance(keys,str): raise TypeError('Expected keys')
        return any(self.has(key) for key in keys)

    def namespaces(self):
        return tuple(self._values)

    def integer(self,key):
        value=self.require(key)
        if type(value) is not int: raise TypeError('Expected integer configuration')
        return value

    def boolean(self,key):
        value=self.require(key)
        if type(value) is not bool: raise TypeError('Expected boolean configuration')
        return value

    def string(self,key):
        value=self.require(key)
        if not isinstance(value,str): raise TypeError('Expected string configuration')
        return value

    def array(self,key):
        value=self.require(key)
        if not isinstance(value,list): raise TypeError('Expected array configuration')
        return value

    @classmethod
    def build(cls, root='.'):
        values = cls.load(root, cached=False)._values
        path = cls.cache_path(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Create the snapshot with owner-only permissions and replace atomically.
        fd, temporary = tempfile.mkstemp(prefix='.config-', dir=path.parent)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as stream:
                json.dump(values, stream, ensure_ascii=False, allow_nan=False, sort_keys=True)
                stream.write('\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)
        return path

    @classmethod
    def clear(cls, root='.'):
        cls.cache_path(root).unlink(missing_ok=True)

    def all(self):
        return copy.deepcopy(self._values)

    def mapping(self,key):
        value=self.require(key)
        if not isinstance(value,dict): raise TypeError('Expected mapping')
        return value

    def floating(self,key):
        import math
        value=self.require(key)
        if type(value) not in (int,float) or not math.isfinite(value): raise TypeError('Expected finite number')
        return float(value)

    def keys(self,namespace):
        return tuple(self.mapping(namespace))

    def with_value(self,key,value):
        if not isinstance(key,str) or not key or any(not part for part in key.split('.')): raise ValueError('Invalid key')
        values=self.all(); node=values; parts=key.split('.')
        for part in parts[:-1]:
            node=node.setdefault(part,{})
            if not isinstance(node,dict): raise ValueError('Scalar configuration parent')
        node[parts[-1]]=copy.deepcopy(value)
        return Config(values)

    def without(self,key):
        if not isinstance(key,str) or not key or any(not p for p in key.split('.')): raise ValueError('Invalid key')
        values=self.all();node=values;parts=key.split('.')
        for part in parts[:-1]:
            if not isinstance(node,dict) or part not in node: return Config(values)
            node=node[part]
        if isinstance(node,dict): node.pop(parts[-1],None)
        return Config(values)

    def overlay(self,values):
        if not isinstance(values,dict): raise TypeError('Expected mapping')
        def merge(a,b):
            return {**a,**{k:merge(a[k],v) if isinstance(v,dict) and isinstance(a.get(k),dict) else copy.deepcopy(v) for k,v in b.items()}}
        return Config(merge(self.all(),values))

    def only(self,*keys):
        result=Config({})
        for key in keys: result=result.with_value(key,self.require(key))
        return result

    def missing(self,keys):
        if not isinstance(keys,(tuple,list)) or len(keys)>500: raise ValueError('Invalid key selection')
        return tuple(k for k in keys if not self.has(k))

    def with_defaults(self,values):
        if not isinstance(values,dict): raise TypeError('Expected mapping')
        return Config(values).overlay(self.all())
