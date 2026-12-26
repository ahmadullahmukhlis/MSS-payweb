"""Stable bounded priority queue; lower integer priority is served first."""
from heapq import heappush,heappop
from itertools import count
class PriorityQueue:
    def __init__(self,capacity):
        if type(capacity) is not int or not 0<=capacity<=100000: raise ValueError("Invalid capacity")
        self._capacity=capacity;self._heap=[];self._sequence=count()
    def push(self,value,priority=0):
        if type(priority) is not int or abs(priority)>2**63-1: raise ValueError("Invalid priority")
        if self.full(): raise ValueError("Queue full")
        heappush(self._heap,(priority,next(self._sequence),value))
    def pop(self):
        p,_,v=heappop(self._heap)
        return p,v
    def peek(self):
        p,_,v=self._heap[0]
        return p,v
    def size(self): return len(self._heap)
    def remaining(self): return self._capacity-self.size()
    def full(self): return self.remaining()==0
    def empty(self): return not self._heap
    def snapshot(self): return tuple((p,v) for p,_,v in sorted(self._heap))
    def drain(self):
        return tuple(self.pop() for _ in range(self.size()))
    def clear(self): self._heap.clear()
