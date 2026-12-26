"""Mutable multimap with bounded total entries and snapshot reads."""
class MultiMap:
    def __init__(self,*,limit=10000):
        if type(limit) is not int or not 0<=limit<=100000: raise ValueError("Invalid limit")
        self._limit=limit;self._data={};self._count=0
    def add(self,key,value):
        if self._count>=self._limit: raise ValueError("Capacity exceeded")
        self._data.setdefault(key,[]).append(value);self._count+=1
    def get(self,key): return tuple(self._data.get(key,()))
    def keys(self): return tuple(self._data)
    def count(self): return self._count
    def remaining(self): return self._limit-self._count
    def discard(self,key,value):
        rows=self._data.get(key)
        if rows is None: return False
        try: rows.remove(value)
        except ValueError: return False
        self._count-=1
        if not rows: del self._data[key]
        return True
    def pop(self,key):
        rows=self._data.pop(key,[]);self._count-=len(rows)
        return tuple(rows)
    def clear(self): self._data.clear();self._count=0
    def snapshot(self): return {k:tuple(v) for k,v in self._data.items()}
    def contains(self,key,value): return value in self.get(key)
