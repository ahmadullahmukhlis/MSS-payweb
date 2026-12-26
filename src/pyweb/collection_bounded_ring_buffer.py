"""Bounded FIFO history with explicit eviction reporting."""
from collections import deque
from itertools import islice
class RingBuffer:
    def __init__(self,capacity):
        if type(capacity) is not int or not 1<=capacity<=100000: raise ValueError("Invalid capacity")
        self._capacity=capacity;self._rows=deque()
    def push(self,value):
        evicted=()
        if self.full(): evicted=(self._rows.popleft(),)
        self._rows.append(value)
        return evicted
    def extend(self,values):
        rows=tuple(islice(values,100001))
        if len(rows)>100000: raise ValueError("Input budget exceeded")
        return tuple(v for row in rows for v in self.push(row))
    def size(self): return len(self._rows)
    def full(self): return self.size()==self._capacity
    def remaining(self): return self._capacity-self.size()
    def snapshot(self): return tuple(self._rows)
    def oldest(self):
        if not self._rows: raise IndexError("Empty buffer")
        return self._rows[0]
    def newest(self):
        if not self._rows: raise IndexError("Empty buffer")
        return self._rows[-1]
    def pop_oldest(self): return self._rows.popleft()
    def clear(self): self._rows.clear()
