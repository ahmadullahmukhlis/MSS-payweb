"""Bounded sparse integer vector operations with explicit dimensions."""
from collections.abc import Mapping
from itertools import islice
from fractions import Fraction

class SparseVector:
    def __init__(self, size, entries=()):
        if type(size) is not int or not 0<=size<=1000000:
            raise ValueError("Invalid dimension")
        rows=tuple(islice(entries.items() if isinstance(entries,Mapping) else entries,100001))
        if len(rows)>100000: raise ValueError("Entry limit exceeded")
        data={}
        seen=set()
        for i,v in rows:
            if type(i) is not int or not 0<=i<size or i in seen:
                raise ValueError("Invalid or duplicate index")
            if type(v) is not int or abs(v)>2**63-1:
                raise ValueError("Invalid integer value")
            seen.add(i)
            if v: data[i]=v
        self._size=size
        self._data=data
    def dimension(self): return self._size
    def entries(self): return tuple(sorted(self._data.items()))
    def value(self,index):
        if type(index) is not int or not 0<=index<self._size: raise IndexError(index)
        return self._data.get(index,0)
    def nonzero(self): return len(self._data)
    def total(self): return sum(self._data.values())
    def density(self): return Fraction(self.nonzero(),self._size) if self._size else Fraction(0)
    def _compatible(self,other):
        if not isinstance(other,SparseVector) or self._size!=other._size:
            raise ValueError("Dimension mismatch")
    def dot(self,other):
        self._compatible(other)
        return sum(v*other._data.get(i,0) for i,v in self._data.items())
    def add(self,other):
        self._compatible(other)
        keys=self._data.keys()|other._data.keys()
        return SparseVector(self._size,((i,self.value(i)+other.value(i)) for i in keys))
    def scale(self,factor):
        if type(factor) is not int or abs(factor)>2**63-1: raise ValueError("Invalid factor")
        return SparseVector(self._size,((i,v*factor) for i,v in self._data.items()))
    def dense(self,*,limit=10000):
        if type(limit) is not int or not 0<=limit<=100000 or self._size>limit:
            raise ValueError("Dense allocation limit exceeded")
        return tuple(self._data.get(i,0) for i in range(self._size))
