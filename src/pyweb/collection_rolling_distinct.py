"""Rolling distinct counts over a bounded window."""
from collections import Counter,deque
from itertools import islice
from fractions import Fraction
class RollingDistinct:
    def __init__(self,width):
        if type(width) is not int or not 1<=width<=100000: raise ValueError("Invalid width")
        self._width=width;self._rows=deque();self._counts=Counter()
    def push(self,value):
        hash(value)
        self._rows.append(value);self._counts[value]+=1
        if len(self._rows)>self._width:
            old=self._rows.popleft();self._counts[old]-=1
            if not self._counts[old]: del self._counts[old]
        return self.distinct()
    def extend(self,values):
        rows=tuple(islice(values,100001))
        if len(rows)>100000: raise ValueError("Input limit exceeded")
        for v in rows: hash(v)
        return tuple(self.push(v) for v in rows)
    def distinct(self): return len(self._counts)
    def size(self): return len(self._rows)
    def full(self): return self.size()==self._width
    def count(self,value): return self._counts[value]
    def values(self): return tuple(self._rows)
    def frequencies(self): return dict(self._counts)
    def diversity(self): return Fraction(self.distinct(),self.size()) if self.size() else Fraction(0)
    def clear(self): self._rows.clear();self._counts.clear()
