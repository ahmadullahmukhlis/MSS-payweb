"""Bounded prefix-sum index for integer collections."""
from itertools import accumulate,islice
from bisect import bisect_left,bisect_right
from fractions import Fraction

class PrefixIndex:
    def __init__(self, values):
        rows=tuple(islice(values,100001))
        if len(rows)>100000 or any(type(x) is not int or abs(x)>2**63-1 for x in rows):
            raise ValueError("Invalid integer collection")
        self._prefix=(0,*accumulate(rows))
        self._monotonic=all(x>=0 for x in rows)
    def __len__(self): return len(self._prefix)-1
    def _bounds(self,start,stop):
        if type(start) is not int or type(stop) is not int or not 0<=start<=stop<=len(self):
            raise ValueError("Invalid interval")
    def total(self): return self._prefix[-1]
    def sum(self,start,stop):
        self._bounds(start,stop)
        return self._prefix[stop]-self._prefix[start]
    def average(self,start,stop):
        value=self.sum(start,stop)
        return Fraction(value,stop-start) if stop>start else None
    def before(self,index): return self.sum(0,index)
    def after(self,index): return self.sum(index,len(self))
    def value(self,index): return self.sum(index,index+1)
    def windows(self,width):
        if type(width) is not int or not 1<=width<=len(self): raise ValueError("Invalid width")
        return tuple(self.sum(i,i+width) for i in range(len(self)-width+1))
    def first_at_least(self,target):
        if not self._monotonic or type(target) is not int: raise ValueError("Nonnegative values and integer target required")
        index=bisect_left(self._prefix,target)
        return index if index<len(self._prefix) else None
    def last_at_most(self,target):
        if not self._monotonic or type(target) is not int: raise ValueError("Nonnegative values and integer target required")
        index=bisect_right(self._prefix,target)-1
        return index if index>=0 else None
    def partition(self,cuts):
        points=tuple(islice(cuts,len(self)+2))
        if len(points)>len(self)+1 or any(type(x) is not int for x in points): raise ValueError("Invalid cuts")
        bounds=(0,*points,len(self))
        return tuple(self.sum(a,b) for a,b in zip(bounds,bounds[1:]))
