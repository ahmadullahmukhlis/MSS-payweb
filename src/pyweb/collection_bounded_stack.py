"""Capacity-limited stack with atomic bulk admission."""
from itertools import islice
class BoundedStack:
    def __init__(self,capacity):
        if type(capacity) is not int or not 0<=capacity<=100000: raise ValueError("Invalid capacity")
        self._capacity=capacity;self._items=[]
    def push(self,value):
        if self.full(): raise ValueError("Stack full")
        self._items.append(value)
    def extend(self,values):
        rows=tuple(islice(values,self.remaining()+1))
        if len(rows)>self.remaining(): raise ValueError("Stack full")
        self._items.extend(rows)
    def pop(self): return self._items.pop()
    def peek(self): return self._items[-1]
    def size(self): return len(self._items)
    def remaining(self): return self._capacity-self.size()
    def full(self): return self.remaining()==0
    def empty(self): return not self._items
    def snapshot(self): return tuple(self._items)
    def drain(self):
        rows=tuple(reversed(self._items));self._items.clear()
        return rows
