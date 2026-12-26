"""Stable keyed grouping and lookup for bounded collection inputs."""
from itertools import islice
class GroupIndex:
    def __init__(self,values,key):
        rows=tuple(islice(values,100001))
        if len(rows)>100000: raise ValueError("Input limit exceeded")
        groups={}
        for value in rows: groups.setdefault(key(value),[]).append(value)
        self._groups={k:tuple(v) for k,v in groups.items()}
    def keys(self): return tuple(self._groups)
    def group(self,key): return self._groups.get(key,())
    def count(self,key): return len(self.group(key))
    def counts(self): return {k:len(v) for k,v in self._groups.items()}
    def first(self,key):
        rows=self.group(key)
        return rows[0] if rows else None
    def last(self,key):
        rows=self.group(key)
        return rows[-1] if rows else None
    def map_groups(self,fn): return {k:fn(v) for k,v in self._groups.items()}
    def filter_keys(self,predicate): return tuple(k for k in self._groups if predicate(k))
    def flatten(self): return tuple(v for rows in self._groups.values() for v in rows)
    def largest(self): return max(self._groups,key=self.count,default=None)
