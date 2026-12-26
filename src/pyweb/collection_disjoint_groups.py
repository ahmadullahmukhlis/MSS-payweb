"""Bounded disjoint-set collection for grouping connected records."""
from itertools import islice

class DisjointGroups:
    def __init__(self, values, *, limit=100000):
        if type(limit) is not int or not 0<=limit<=100000:
            raise ValueError("Invalid limit")
        rows=tuple(islice(values,limit+1))
        if len(rows)>limit:
            raise ValueError("Collection limit exceeded")
        self._parent={v:v for v in rows}
        self._weight=dict.fromkeys(self._parent,1)
        self._count=len(self._parent)
    def representative(self,value):
        parent=self._parent
        while parent[value] != value and parent[value] is not value:
            parent[value]=parent[parent[value]]
            value=parent[value]
        return value
    def union(self,left,right):
        a,b=self.representative(left),self.representative(right)
        if a is b or a==b: return False
        if self._weight[a]<self._weight[b]: a,b=b,a
        self._parent[b]=a
        self._weight[a]+=self._weight.pop(b)
        self._count-=1
        return True
    def connected(self,left,right):
        a,b=self.representative(left),self.representative(right)
        return a is b or a==b
    def group_size(self,value): return self._weight[self.representative(value)]
    def count(self): return self._count
    def size(self): return len(self._parent)
    def contains(self,value): return value in self._parent
    def groups(self):
        result={}
        for value in self._parent:
            result.setdefault(self.representative(value),[]).append(value)
        return tuple(tuple(rows) for rows in result.values())
    def members(self,value):
        root=self.representative(value)
        return tuple(v for v in self._parent if self.connected(v,root))
    def singletons(self):
        return tuple(v for v in self._parent if self.group_size(v)==1)
