"""Double-ended queue with explicit admission limits."""
from collections import deque
class BoundedDeque:
    def __init__(self,capacity):
        if type(capacity) is not int or not 0<=capacity<=100000: raise ValueError("Invalid capacity")
        self._capacity=capacity;self._rows=deque()
    def _admit(self):
        if self.full(): raise ValueError("Queue full")
    def append(self,value): self._admit();self._rows.append(value)
    def appendleft(self,value): self._admit();self._rows.appendleft(value)
    def pop(self): return self._rows.pop()
    def popleft(self): return self._rows.popleft()
    def first(self): return self._rows[0]
    def last(self): return self._rows[-1]
    def size(self): return len(self._rows)
    def full(self): return self.size()==self._capacity
    def snapshot(self): return tuple(self._rows)
    def rotate(self,count):
        if type(count) is not int: raise ValueError("Invalid rotation")
        if self._rows: self._rows.rotate(count%self.size())
