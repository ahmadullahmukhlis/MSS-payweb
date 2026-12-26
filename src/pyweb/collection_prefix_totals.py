"""Immutable integer prefix totals for efficient bounded range queries."""
from itertools import islice,accumulate
from bisect import bisect_left
from fractions import Fraction

class PrefixTotals:
    def __init__(self,values):
        rows=tuple(islice(values,100001))
        if len(rows)>100000 or any(type(v) is not int or not 0<=v<=2**63-1 for v in rows):
            raise ValueError("Expected bounded nonnegative integers")
        self._values=rows
        self._prefix=tuple(accumulate(rows,initial=0))
    def size(self): return len(self._values)
    def values(self): return self._values
    def total(self): return self._prefix[-1]
    def _offset(self,index):
        if type(index) is not int or not 0<=index<=self.size(): raise IndexError(index)
        return index
    def prefix(self,stop): return self._prefix[self._offset(stop)]
    def range_total(self,start,stop):
        start,stop=self._offset(start),self._offset(stop)
        if start>stop: raise ValueError("Reversed range")
        return self._prefix[stop]-self._prefix[start]
    def suffix(self,start): return self.range_total(start,self.size())
    def range_mean(self,start,stop):
        total=self.range_total(start,stop)
        if start==stop: raise ValueError("Empty range")
        return Fraction(total,stop-start)
    def lower_bound(self,target):
        if type(target) is not int or target<0: raise ValueError("Invalid target")
        index=bisect_left(self._prefix,target)
        return index if index<=self.size() else None
    def windows(self,width):
        if type(width) is not int or not 1<=width<=100000: raise ValueError("Invalid width")
        return tuple(self.range_total(i,i+width) for i in range(self.size()-width+1))
    def share(self,start,stop):
        amount=self.range_total(start,stop)
        if not self.total(): raise ValueError("Zero total")
        return Fraction(amount,self.total())
