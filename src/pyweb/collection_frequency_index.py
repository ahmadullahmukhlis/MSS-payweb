"""Bounded frequency indexing for hashable collection elements."""
from collections import Counter
from itertools import islice
from fractions import Fraction

class FrequencyIndex:
    def __init__(self,values):
        rows=tuple(islice(values,100001))
        if len(rows)>100000: raise ValueError("Collection exceeds limit")
        self._counts=Counter(rows)
        self._total=len(rows)
    def total(self): return self._total
    def distinct(self): return len(self._counts)
    def count(self,value): return self._counts[value]
    def proportion(self,value):
        return Fraction(self.count(value),self._total) if self._total else Fraction(0)
    def most_common(self,limit):
        if type(limit) is not int or not 0<=limit<=100000: raise ValueError("Invalid limit")
        return tuple(self._counts.most_common(limit))
    def modes(self):
        maximum=max(self._counts.values(),default=0)
        return tuple(k for k,v in self._counts.items() if v==maximum)
    def unique(self): return tuple(k for k,v in self._counts.items() if v==1)
    def repeated(self): return tuple(k for k,v in self._counts.items() if v>1)
    def at_least(self,minimum):
        if type(minimum) is not int or minimum<1: raise ValueError("Invalid frequency")
        return tuple(k for k,v in self._counts.items() if v>=minimum)
    def histogram(self):
        return dict(Counter(self._counts.values()))
