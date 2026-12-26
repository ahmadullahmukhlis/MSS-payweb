"""Immutable circular collection navigation."""
from itertools import islice
class CircularIndex:
    def __init__(self,values):
        rows=tuple(islice(values,100001))
        if not 1<=len(rows)<=100000: raise ValueError("Invalid collection size")
        self._rows=rows
    def size(self): return len(self._rows)
    def normalize(self,index):
        if type(index) is not int: raise ValueError("Invalid index")
        return index%self.size()
    def value(self,index): return self._rows[self.normalize(index)]
    def next(self,index): return self.normalize(index+1) if type(index) is int else self.normalize(index)
    def previous(self,index): return self.normalize(index-1) if type(index) is int else self.normalize(index)
    def distance(self,start,end): return (self.normalize(end)-self.normalize(start))%self.size()
    def rotate(self,index):
        i=self.normalize(index)
        return self._rows[i:]+self._rows[:i]
    def window(self,start,count):
        start=self.normalize(start)
        if type(count) is not int or not 0<=count<=100000: raise ValueError("Invalid window")
        return tuple(self.value(start+i) for i in range(count))
    def shortest_distance(self,start,end):
        d=self.distance(start,end)
        return min(d,self.size()-d)
    def pairs(self):
        return tuple((v,self.value(i+1)) for i,v in enumerate(self._rows))
