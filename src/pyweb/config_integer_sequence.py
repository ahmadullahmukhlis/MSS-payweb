"""Bounded integer arithmetic progression configuration."""
class IntegerSequence:
    def __init__(self,start,stop,step=1):
        if any(type(v) is not int or abs(v)>2**63-1 for v in (start,stop,step)) or step==0: raise ValueError("Invalid progression")
        self._range=range(start,stop,step)
        if len(self._range)>100000: raise ValueError("Sequence limit exceeded")
    def count(self): return len(self._range)
    def values(self): return tuple(self._range)
    def contains(self,value):
        return type(value) is int and value in self._range
    def index(self,value):
        if not self.contains(value): raise ValueError("Value outside sequence")
        return self._range.index(value)
    def value(self,index):
        if type(index) is not int or not 0<=index<self.count(): raise IndexError(index)
        return self._range[index]
    def first(self): return self.value(0) if self.count() else None
    def last(self): return self.value(self.count()-1) if self.count() else None
    def total(self): return self.count()*(self.first()+self.last())//2 if self.count() else 0
    def page(self,offset,size):
        if type(offset) is not int or type(size) is not int or not 0<=offset<=self.count() or not 0<=size<=10000: raise ValueError("Invalid page")
        return tuple(self._range[offset:offset+size])
    def reverse(self): return tuple(reversed(self._range))
