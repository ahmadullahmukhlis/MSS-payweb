"""Validate and compose bounded index permutations."""
from itertools import islice
class Permutation:
    def __init__(self,indices):
        rows=tuple(islice(indices,100001))
        if len(rows)>100000 or any(type(i) is not int or not 0<=i<len(rows) for i in rows) or len(set(rows))!=len(rows): raise ValueError("Invalid permutation")
        self._indices=rows
    def indices(self): return self._indices
    def size(self): return len(self._indices)
    def apply(self,values):
        rows=tuple(islice(values,self.size()+1))
        if len(rows)!=self.size(): raise ValueError("Size mismatch")
        return tuple(rows[i] for i in self._indices)
    def inverse(self):
        rows=[0]*self.size()
        for i,v in enumerate(self._indices): rows[v]=i
        return Permutation(rows)
    def compose(self,other):
        if not isinstance(other,Permutation) or self.size()!=other.size(): raise ValueError("Size mismatch")
        return Permutation(other.apply(self._indices))
    def fixed_points(self): return tuple(i for i,v in enumerate(self._indices) if i==v)
    def is_identity(self): return len(self.fixed_points())==self.size()
    def cycles(self):
        seen=set(); result=[]
        for i in range(self.size()):
            if i in seen: continue
            cycle=[]
            while i not in seen:
                seen.add(i);cycle.append(i);i=self._indices[i]
            result.append(tuple(cycle))
        return tuple(result)
    def parity(self): return (self.size()-len(self.cycles()))%2
    def moved_count(self): return self.size()-len(self.fixed_points())
