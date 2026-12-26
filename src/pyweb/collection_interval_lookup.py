"""Index nonoverlapping half-open integer intervals for fast record lookup."""
from bisect import bisect_right,bisect_left
from itertools import islice

class IntervalLookup:
    def __init__(self, intervals):
        rows=tuple(islice(intervals,100001))
        if len(rows)>100000: raise ValueError("Interval budget exceeded")
        for start,end,_ in rows:
            if type(start) is not int or type(end) is not int or start>=end:
                raise ValueError("Invalid interval")
        self._rows=tuple(sorted(rows,key=lambda row:row[0]))
        if any(a[1]>b[0] for a,b in zip(self._rows,self._rows[1:])):
            raise ValueError("Overlapping intervals")
        self._starts=tuple(row[0] for row in self._rows)
        self._ends=tuple(row[1] for row in self._rows)
    def size(self): return len(self._rows)
    def intervals(self): return self._rows
    def locate(self,point):
        if type(point) is not int: raise ValueError("Integer point required")
        i=bisect_right(self._starts,point)-1
        return self._rows[i] if i>=0 and point<self._ends[i] else None
    def contains(self,point): return self.locate(point) is not None
    def get(self,point,default=None):
        row=self.locate(point)
        return row[2] if row is not None else default
    def intersecting(self,start,end):
        if type(start) is not int or type(end) is not int or start>end:
            raise ValueError("Invalid range")
        if start==end: return ()
        return self._rows[bisect_right(self._ends,start):bisect_left(self._starts,end)]
    def coverage(self,start,end):
        return sum(min(end,b)-max(start,a) for a,b,_ in self.intersecting(start,end))
    def gaps(self,start,end):
        rows=self.intersecting(start,end)
        result=[]; cursor=start
        for a,b,_ in rows:
            if a>cursor: result.append((cursor,a))
            cursor=min(end,b)
        if cursor<end: result.append((cursor,end))
        return tuple(result)
    def total_coverage(self): return sum(b-a for a,b,_ in self._rows)
    def bounds(self):
        return (self._starts[0],self._ends[-1]) if self._rows else None
