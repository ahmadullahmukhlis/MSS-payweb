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

    @property
    def miss_rate(self):
        return self.misses / self.total if self.total else None

    def record(self, *, hit):
        if type(hit) is not bool:
            raise TypeError("Expected boolean cache result")
        return CacheStatistics(self.hits + int(hit), self.misses + int(not hit))

    def record_many(self,results):
        from itertools import islice
        rows=tuple(islice(results,10001))
        if len(rows)>10000 or any(type(v) is not bool for v in rows): raise ValueError('Invalid cache results')
        hits=sum(rows)
        return self.merge(CacheStatistics(hits,len(rows)-hits))

    @classmethod
    def combine(cls,statistics):
        from itertools import islice
        rows=tuple(islice(statistics,10001))
        if len(rows)>10000 or any(not isinstance(v,cls) for v in rows): raise ValueError('Invalid statistics')
        return cls(sum(v.hits for v in rows),sum(v.misses for v in rows))

    def delta(self,previous):
        if not isinstance(previous,CacheStatistics) or self.hits<previous.hits or self.misses<previous.misses: raise ValueError('Counters moved backward')
        return CacheStatistics(self.hits-previous.hits,self.misses-previous.misses)

    def hit_percent(self):
        return None if self.hit_rate is None else self.hit_rate*100

    def miss_percent(self):
        return None if self.miss_rate is None else self.miss_rate*100

    def meets_target(self,minimum,*,min_samples=1):
        import math
        if type(minimum) not in (int,float) or not math.isfinite(minimum) or not 0<=minimum<=1 or type(min_samples) is not int or min_samples<1: raise ValueError('Invalid target')
        return self.total>=min_samples and self.hit_rate>=minimum

    def additional_hits(self,minimum):
        from fractions import Fraction
        if type(minimum) not in (int,float) or not 0<=minimum<1: raise ValueError('Invalid target')
        p=Fraction(str(minimum));need=(p*self.total-self.hits)/(1-p)
        return max(0,-(-need.numerator//need.denominator))

    def as_dict(self):
        return {'hits':self.hits,'misses':self.misses,'total':self.total,'hit_rate':self.hit_rate}

    @classmethod
    def from_dict(cls,values):
        if not isinstance(values,dict) or set(values)!={'hits','misses'}: raise ValueError('Invalid counter document')
        return cls(**values)

    def compare(self,other):
        if not isinstance(other,CacheStatistics) or not self.total or not other.total: raise ValueError('Nonempty samples required')
        a=self.hits*other.total;b=other.hits*self.total
        return (a>b)-(a<b)
