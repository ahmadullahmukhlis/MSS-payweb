"""Deterministic weighted choice plans using integer tickets."""
from itertools import islice,accumulate
from bisect import bisect_right
from fractions import Fraction
class WeightedChoice:
    def __init__(self,entries):
        rows=tuple(islice(entries,1001))
        if not 1<=len(rows)<=1000: raise ValueError("Invalid choice count")
        self._weights={}
        for key,weight in rows:
            if key in self._weights or type(weight) is not int or not 1<=weight<=10**9: raise ValueError("Invalid choice")
            self._weights[key]=weight
        self._keys=tuple(self._weights)
        self._ends=tuple(accumulate(self._weights.values()))
    def total(self): return self._ends[-1]
    def keys(self): return self._keys
    def weight(self,key): return self._weights[key]
    def probability(self,key): return Fraction(self.weight(key),self.total())
    def select(self,ticket):
        if type(ticket) is not int or not 0<=ticket<self.total(): raise ValueError("Invalid ticket")
        return self._keys[bisect_right(self._ends,ticket)]
    def sample(self,rng): return self.select(rng.randrange(self.total()))
    def intervals(self): return tuple((key,0 if i==0 else self._ends[i-1],self._ends[i]) for i,key in enumerate(self._keys))
    def most_weighted(self): return max(self._keys,key=self.weight)
    def least_weighted(self): return min(self._keys,key=self.weight)
    def probabilities(self): return {key:self.probability(key) for key in self._keys}
