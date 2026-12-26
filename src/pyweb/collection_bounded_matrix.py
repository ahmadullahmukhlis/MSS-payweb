"""Small immutable rectangular integer matrix operations."""
from itertools import islice
class IntegerMatrix:
    def __init__(self,rows):
        outer=tuple(islice(rows,257))
        if len(outer)>256: raise ValueError("Row limit exceeded")
        data=tuple(tuple(islice(row,257)) for row in outer)
        width=len(data[0]) if data else 0
        if width>256 or any(len(row)!=width or any(type(x) is not int or abs(x)>2**63-1 for x in row) for row in data): raise ValueError("Invalid matrix")
        self._rows=data;self._width=width
    def shape(self): return len(self._rows),self._width
    def rows(self): return self._rows
    def row(self,index):
        if type(index) is not int or not 0<=index<len(self._rows): raise IndexError(index)
        return self._rows[index]
    def column(self,index):
        if type(index) is not int or not 0<=index<self._width: raise IndexError(index)
        return tuple(row[index] for row in self._rows)
    def transpose(self): return tuple(self.column(i) for i in range(self._width))
    def row_totals(self): return tuple(map(sum,self._rows))
    def column_totals(self): return tuple(map(sum,self.transpose()))
    def total(self): return sum(self.row_totals())
    def diagonal(self): return tuple(self._rows[i][i] for i in range(min(self.shape())))
    def add(self,other):
        if not isinstance(other,IntegerMatrix) or self.shape()!=other.shape(): raise ValueError("Shape mismatch")
        return IntegerMatrix(tuple(tuple(a+b for a,b in zip(x,y)) for x,y in zip(self._rows,other._rows)))
