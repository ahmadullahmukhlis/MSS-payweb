from dataclasses import dataclass
@dataclass(frozen=True)
class CacheStatistics:
    hits:int=0
    misses:int=0
    def __post_init__(self):
        if any(type(v) is not int or v<0 for v in (self.hits,self.misses)): raise ValueError("Invalid counters")
    @property
    def total(self): return self.hits+self.misses
    @property
    def hit_rate(self): return self.hits/self.total if self.total else None
    def merge(self,other):
        if not isinstance(other,CacheStatistics): raise TypeError("Expected statistics")
        return CacheStatistics(self.hits+other.hits,self.misses+other.misses)
