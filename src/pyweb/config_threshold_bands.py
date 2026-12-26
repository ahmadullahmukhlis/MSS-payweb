"""Ordered integer threshold bands for deterministic classification."""
from bisect import bisect_right
from itertools import islice
class ThresholdBands:
    def __init__(self,thresholds,labels):
        cuts=tuple(islice(thresholds,1001));names=tuple(islice(labels,1002))
        if len(cuts)>1000 or len(names)!=len(cuts)+1 or any(type(v) is not int for v in cuts) or any(a>=b for a,b in zip(cuts,cuts[1:])) or any(not isinstance(s,str) or not s for s in names) or len(set(names))!=len(names): raise ValueError("Invalid threshold bands")
        self._cuts=cuts;self._labels=names
    def index(self,value):
        if type(value) is not int: raise ValueError("Integer required")
        return bisect_right(self._cuts,value)
    def classify(self,value): return self._labels[self.index(value)]
    def labels(self): return self._labels
    def thresholds(self): return self._cuts
    def bounds(self,label):
        i=self._labels.index(label)
        return (self._cuts[i-1] if i else None,self._cuts[i] if i<len(self._cuts) else None)
    def classify_many(self,values):
        rows=tuple(islice(values,100001))
        if len(rows)>100000: raise ValueError("Input budget exceeded")
        return tuple(map(self.classify,rows))
    def histogram(self,values):
        result=dict.fromkeys(self._labels,0)
        for name in self.classify_many(values): result[name]+=1
        return result
    def same_band(self,a,b): return self.index(a)==self.index(b)
    def crossing(self,a,b): return self.index(b)-self.index(a)
    def inventory(self): return {k:self.bounds(k) for k in self._labels}
