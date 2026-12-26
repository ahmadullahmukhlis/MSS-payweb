"""Insertion-ordered set with explicit capacity and atomic batch admission."""
from itertools import islice
class OrderedSet:
    def __init__(self,capacity=10000):
        if type(capacity) is not int or not 0<=capacity<=100000: raise ValueError("Invalid capacity")
        self._capacity=capacity;self._items={}
    def add(self,value):
        if value in self._items: return False
        if self.size()==self._capacity: raise ValueError("Set full")
        self._items[value]=None
        return True
    def update(self,values):
        rows=tuple(islice(values,100001))
        if len(rows)>100000: raise ValueError("Input limit exceeded")
        new=dict.fromkeys(v for v in rows if v not in self._items)
        if len(new)>self._capacity-self.size(): raise ValueError("Set full")
        self._items.update(new)
        return len(new)
    def discard(self,value):
        if value not in self._items: return False
        del self._items[value];return True
    def contains(self,value): return value in self._items
    def size(self): return len(self._items)
    def snapshot(self): return tuple(self._items)
    def first(self):
        if not self._items: raise IndexError("Empty set")
        return next(iter(self._items))
    def last(self):
        if not self._items: raise IndexError("Empty set")
        return next(reversed(self._items))
    def move_to_end(self,value):
        if value not in self._items: raise KeyError(value)
        del self._items[value];self._items[value]=None
    def clear(self): self._items.clear()
