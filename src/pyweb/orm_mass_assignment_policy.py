from collections.abc import Mapping
class AssignmentPolicy:
    def __init__(self,fillable,*,guarded=()):
        if isinstance(fillable,str) or isinstance(guarded,str): raise TypeError("Expected collections")
        self.fillable=frozenset(fillable)
        self.guarded=frozenset(guarded)
        if any(not isinstance(k,str) or not k.isidentifier() for k in self.fillable|self.guarded): raise ValueError("Invalid field")
    def allows(self,key):
        return key in self.fillable and key not in self.guarded
    def filter(self,values,*,strict=True):
        if not isinstance(values,Mapping): raise TypeError("Expected mapping")
        if strict and any(not self.allows(k) for k in values): raise ValueError("Unassignable attribute")
        return {k:v for k,v in values.items() if self.allows(k)}
