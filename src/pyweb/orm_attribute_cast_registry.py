from collections.abc import Mapping

class CastRegistry:
    def __init__(self, casts):
        if not isinstance(casts,Mapping) or any(not isinstance(k,str) or not callable(v) for k,v in casts.items()):
            raise ValueError("Invalid casts")
        self._casts=dict(casts)
    def cast(self,attributes):
        if not isinstance(attributes,Mapping): raise TypeError("Expected mapping")
        return {k:self._casts[k](v) if k in self._casts and v is not None else v for k,v in attributes.items()}
    def fields(self):
        return tuple(self._casts)
