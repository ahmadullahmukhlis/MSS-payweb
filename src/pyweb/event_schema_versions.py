from collections.abc import Mapping
from copy import deepcopy

class EventSchemaVersions:
    def __init__(self):
        self._steps={}
    def register(self,name,source,transform):
        if not isinstance(name,str) or not name or type(source) is not int or source<1 or not callable(transform): raise ValueError("Invalid schema migration")
        key=(name,source)
        if key in self._steps: raise ValueError("Migration already registered")
        self._steps[key]=transform
    def upgrade(self,name,payload,source,target):
        if not isinstance(name,str) or not name or not isinstance(payload,Mapping) or type(source) is not int or type(target) is not int or not 1<=source<=target or target-source>1000: raise ValueError("Invalid upgrade")
        steps=[self._steps.get((name,version)) for version in range(source,target)]
        if any(step is None for step in steps): raise ValueError("Missing schema migration")
        result=deepcopy(dict(payload))
        for step in steps:
            from .orm_tools import sync_call
            result=sync_call(step,result)
            if not isinstance(result,Mapping): raise TypeError("Migration must return mapping")
            result=deepcopy(dict(result))
        return result
    def sources(self,name):
        return tuple(sorted(version for event,version in self._steps if event==name))

    def can_upgrade(self,name,source,target):
        if not isinstance(name,str) or not name or type(source) is not int or type(target) is not int or not 1<=source<=target or target-source>1000:raise ValueError("Invalid upgrade")
        return all((name,version) in self._steps for version in range(source,target))

    def events(self):
        return tuple(sorted({name for name,_ in self._steps}))

    def has(self,name,source):
        return (name,source) in self._steps

    def unregister(self,name,source):
        return self._steps.pop((name,source),None) is not None

    def forget(self,name):
        keys=tuple(key for key in self._steps if key[0]==name)
        for key in keys: del self._steps[key]
        return len(keys)

    def clear(self):
        count=len(self._steps);self._steps.clear();return count

    def catalog(self):
        return {name:self.sources(name) for name in self.events()}

    def missing_steps(self,name,source,target):
        if not isinstance(name,str) or not name or type(source) is not int or type(target) is not int or not 1<=source<=target or target-source>1000: raise ValueError('Invalid upgrade')
        return tuple(v for v in range(source,target) if not self.has(name,v))

    def reachable_version(self,name,source,*,maximum=1000):
        if type(source) is not int or source<1 or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid version budget')
        for version in range(source,source+maximum):
            if not self.has(name,version): return version
        return source+maximum

    def upgrade_latest(self,name,payload,source):
        target=self.reachable_version(name,source)
        return {'version':target,'payload':self.upgrade(name,payload,source,target)}

    def register_chain(self,name,source,transforms):
        if not isinstance(name,str) or not name or type(source) is not int or source<1 or not isinstance(transforms,(list,tuple)) or not 1<=len(transforms)<=1000 or any(not callable(fn) for fn in transforms): raise ValueError('Invalid migration chain')
        keys=tuple((name,source+i) for i in range(len(transforms)))
        if any(key in self._steps for key in keys): raise ValueError('Duplicate migration')
        self._steps.update(zip(keys,transforms))
