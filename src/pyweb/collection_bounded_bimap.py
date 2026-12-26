"""Bounded one-to-one mapping with reverse lookups."""
class BiMap:
    def __init__(self,capacity=10000):
        if type(capacity) is not int or not 0<=capacity<=100000: raise ValueError("Invalid capacity")
        self._capacity=capacity;self._forward={};self._reverse={}
    def add(self,key,value):
        hash(key);hash(value)
        if key in self._forward or value in self._reverse: raise ValueError("Duplicate mapping")
        if self.size()>=self._capacity: raise ValueError("Mapping full")
        self._forward[key]=value;self._reverse[value]=key
    def get(self,key): return self._forward[key]
    def reverse(self,value): return self._reverse[value]
    def has_key(self,key): return key in self._forward
    def has_value(self,value): return value in self._reverse
    def remove_key(self,key):
        value=self._forward.pop(key);del self._reverse[value]
        return value
    def remove_value(self,value):
        key=self._reverse.pop(value);del self._forward[key]
        return key
    def size(self): return len(self._forward)
    def snapshot(self): return dict(self._forward)
    def clear(self): self._forward.clear();self._reverse.clear()
