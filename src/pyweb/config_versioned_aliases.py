"""Explicit configuration key aliases with collision detection."""
from collections.abc import Mapping
class ConfigAliases:
    def __init__(self,aliases):
        if not isinstance(aliases,Mapping) or len(aliases)>1000: raise ValueError("Invalid aliases")
        self._aliases=dict(aliases)
        if any(not isinstance(k,str) or not k or not isinstance(v,str) or not v or k==v or v in self._aliases for k,v in self._aliases.items()):
            raise ValueError("Aliases must point directly to canonical keys")
    def canonical(self,key): return self._aliases.get(key,key)
    def is_alias(self,key): return key in self._aliases
    def aliases_for(self,key): return tuple(k for k,v in self._aliases.items() if v==key)
    def inventory(self): return dict(self._aliases)
    def normalize(self,values):
        if not isinstance(values,Mapping) or len(values)>1000: raise ValueError("Invalid settings")
        result={}
        for k,v in values.items():
            if not isinstance(k,str) or not k: raise ValueError("Invalid setting key")
            target=self.canonical(k)
            if target in result: raise ValueError("Conflicting alias and canonical setting")
            result[target]=v
        return result
    def used_aliases(self,values):
        self.normalize(values)
        return tuple(k for k in values if self.is_alias(k))
    def missing(self,values,required):
        from itertools import islice
        rows=tuple(islice(required,1001))
        if len(rows)>1000: raise ValueError("Required keys exceed limit")
        normalized=self.normalize(values)
        return tuple(dict.fromkeys(self.canonical(k) for k in rows if self.canonical(k) not in normalized))
    def require(self,values,required):
        if self.missing(values,required): raise ValueError("Required settings missing")
        return self.normalize(values)
    def with_defaults(self,values,defaults):
        merged=self.normalize(defaults);merged.update(self.normalize(values))
        if len(merged)>1000: raise ValueError("Settings limit exceeded")
        return merged
    def report(self,values):
        normalized=self.normalize(values)
        return {"keys":tuple(normalized),"aliases":self.used_aliases(values)}
