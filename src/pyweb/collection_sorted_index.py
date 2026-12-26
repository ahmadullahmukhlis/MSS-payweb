"""Immutable bounded index for sorted comparable collection values."""
from bisect import bisect_left,bisect_right
from itertools import islice

class SortedIndex:
    def __init__(self,values):
        rows=tuple(islice(values,100001))
        if len(rows)>100000: raise ValueError("Collection limit exceeded")
        self._rows=tuple(sorted(rows))
    def values(self): return self._rows
    def lower_bound(self,value): return bisect_left(self._rows,value)
    def upper_bound(self,value): return bisect_right(self._rows,value)
    def count(self,value): return self.upper_bound(value)-self.lower_bound(value)
    def contains(self,value): return bool(self.count(value))
    def floor(self,value):
        i=self.upper_bound(value)
        return self._rows[i-1] if i else None
    def ceiling(self,value):
        i=self.lower_bound(value)
        return self._rows[i] if i<len(self._rows) else None
    def between(self,low,high,*,include_high=True):
        if high<low or type(include_high) is not bool: raise ValueError("Invalid range")
        stop=self.upper_bound(high) if include_high else self.lower_bound(high)
        return self._rows[self.lower_bound(low):stop]
    def rank(self,value): return self.lower_bound(value)+1
    def kth(self,index):
        if type(index) is not int or not 0<=index<len(self._rows): raise IndexError(index)
        return self._rows[index]
