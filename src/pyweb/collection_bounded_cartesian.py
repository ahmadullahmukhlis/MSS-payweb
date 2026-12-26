"""Budgeted Cartesian collection products with mixed-radix indexing."""
from itertools import islice,product
from math import prod
class CartesianIndex:
    def __init__(self,axes,*,limit=100000):
        if type(limit) is not int or not 0<=limit<=100000: raise ValueError("Invalid limit")
        outer=tuple(islice(axes,33))
        if len(outer)>32: raise ValueError("Too many axes")
        self._axes=tuple(tuple(islice(axis,100001)) for axis in outer)
        if sum(map(len,self._axes))>100000: raise ValueError("Axis budget exceeded")
        self._shape=tuple(map(len,self._axes)); self._count=prod(self._shape)
        if self._count>limit: raise ValueError("Product exceeds limit")
    def shape(self): return self._shape
    def count(self): return self._count
    def dimensions(self): return len(self._axes)
    def coordinates(self,index):
        if type(index) is not int or not 0<=index<self._count: raise IndexError(index)
        result=[]
        for size in reversed(self._shape):
            index,offset=divmod(index,size); result.append(offset)
        return tuple(reversed(result))
    def index(self,coordinates):
        coords=tuple(islice(coordinates,33))
        if len(coords)!=self.dimensions(): raise ValueError("Wrong dimensions")
        result=0
        for i,size in zip(coords,self._shape):
            if type(i) is not int or not 0<=i<size: raise ValueError("Invalid coordinate")
            result=result*size+i
        return result
    def row(self,index): return tuple(axis[i] for axis,i in zip(self._axes,self.coordinates(index)))
    def rows(self): return tuple(product(*self._axes))
    def first(self): return self.row(0) if self._count else None
    def last(self): return self.row(self._count-1) if self._count else None
    def page(self,offset,size):
        if type(offset) is not int or type(size) is not int or not 0<=offset<=self._count or not 0<=size<=10000: raise ValueError("Invalid page")
        return tuple(self.row(i) for i in range(offset,min(offset+size,self._count)))
