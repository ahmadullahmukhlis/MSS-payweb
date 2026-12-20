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
