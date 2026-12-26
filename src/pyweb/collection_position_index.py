"""Bounded positional index for repeated hashable values."""
from itertools import islice
from bisect import bisect_left,bisect_right
class PositionIndex:
    def __init__(self,values):
        rows=tuple(islice(values,100001))
        if len(rows)>100000: raise ValueError("Input limit exceeded")
        positions={}
        for i,value in enumerate(rows): positions.setdefault(value,[]).append(i)
        self._positions={k:tuple(v) for k,v in positions.items()}
        self._size=len(rows)
    def positions(self,value): return self._positions.get(value,())
    def first(self,value):
        rows=self.positions(value)
        return rows[0] if rows else None
    def last(self,value):
        rows=self.positions(value)
        return rows[-1] if rows else None
    def count(self,value): return len(self.positions(value))
    def _offset(self,index):
        if type(index) is not int or not 0<=index<=self._size: raise ValueError("Invalid offset")
        return index
    def next(self,value,index):
        rows=self.positions(value); i=bisect_left(rows,self._offset(index))
        return rows[i] if i<len(rows) else None
    def previous(self,value,index):
        rows=self.positions(value); i=bisect_right(rows,self._offset(index))-1
        return rows[i] if i>=0 else None
    def between(self,value,start,stop):
        start,stop=self._offset(start),self._offset(stop)
        if start>stop: raise ValueError("Reversed range")
        rows=self.positions(value)
        return rows[bisect_left(rows,start):bisect_left(rows,stop)]
    def gaps(self,value):
        rows=self.positions(value)
        return tuple(b-a for a,b in zip(rows,rows[1:]))
    def repeated(self): return tuple(k for k,v in self._positions.items() if len(v)>1)
    def singletons(self): return tuple(k for k,v in self._positions.items() if len(v)==1)
