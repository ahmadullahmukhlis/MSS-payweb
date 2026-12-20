from copy import deepcopy
from collections.abc import Mapping
class AttributeChanges:
    def __init__(self,original):
        if not isinstance(original,Mapping): raise TypeError("Expected mapping")
        self._original=deepcopy(dict(original))
    def dirty(self,current):
        if not isinstance(current,Mapping): raise TypeError("Expected mapping")
        return {k:deepcopy(v) for k,v in current.items() if k not in self._original or v!=self._original[k]}
    def removed(self,current):
        return tuple(k for k in self._original if k not in current)
    def changed(self,current):
        return bool(self.dirty(current) or self.removed(current))
    def sync(self,current):
        if not isinstance(current,Mapping): raise TypeError("Expected mapping")
        self._original=deepcopy(dict(current))
