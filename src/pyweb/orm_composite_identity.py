from collections.abc import Mapping
from dataclasses import dataclass

@dataclass(frozen=True)
class CompositeIdentity:
    fields: tuple
    def __post_init__(self):
        if not isinstance(self.fields,tuple) or not self.fields or any(not isinstance(f,str) or not f.isidentifier() for f in self.fields) or len(set(self.fields))!=len(self.fields):
            raise ValueError("Invalid identity fields")
    def key(self,attributes):
        if not isinstance(attributes,Mapping) or any(f not in attributes or attributes[f] is None for f in self.fields):
            raise ValueError("Missing identity")
        key=tuple(attributes[f] for f in self.fields)
        hash(key)
        return key
    def filters(self,attributes):
        return dict(zip(self.fields,self.key(attributes)))
