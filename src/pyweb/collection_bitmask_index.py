"""Immutable bounded bitmask index for nonnegative integer positions."""
from itertools import islice
class BitmaskIndex:
    def __init__(self,size,positions=()):
        if type(size) is not int or not 0<=size<=100000: raise ValueError("Invalid size")
        rows=tuple(islice(positions,100001))
        if len(rows)>100000: raise ValueError("Position budget exceeded")
        mask=0
        for i in rows:
            if type(i) is not int or not 0<=i<size: raise ValueError("Invalid position")
            mask|=1<<i
        self._size=size; self._mask=mask
    def size(self): return self._size
    def count(self): return self._mask.bit_count()
    def contains(self,i):
        if type(i) is not int or not 0<=i<self._size: raise IndexError(i)
        return bool(self._mask & (1<<i))
    def positions(self):
        mask=self._mask; result=[]
        while mask:
            bit=mask & -mask; result.append(bit.bit_length()-1); mask^=bit
        return tuple(result)
    def _combine(self,other,op):
        if not isinstance(other,BitmaskIndex) or other._size!=self._size: raise ValueError("Size mismatch")
        result=BitmaskIndex(self._size); result._mask=op(self._mask,other._mask)
        return result
    def union(self,other): return self._combine(other,lambda a,b:a|b)
    def intersection(self,other): return self._combine(other,lambda a,b:a&b)
    def difference(self,other): return self._combine(other,lambda a,b:a&~b)
    def symmetric_difference(self,other): return self._combine(other,lambda a,b:a^b)
    def complement(self):
        result=BitmaskIndex(self._size); result._mask=((1<<self._size)-1)^self._mask
        return result
    def is_subset(self,other): return self.difference(other).count()==0
