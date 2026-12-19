"""Normalize finite bounded vectors without overflow-prone squared magnitudes."""
from math import isfinite,fsum,sqrt
from itertools import islice

def unit_vector(vector,*,dimension,minimum_norm=0.0):
    if type(dimension) is not int or not 1<=dimension<=8192 or type(minimum_norm) not in (int,float) or not isfinite(minimum_norm) or minimum_norm<0:
        raise ValueError("Invalid vector policy")
    values=list(islice(vector,dimension+1))
    if len(values)!=dimension or any(type(v) not in (int,float) or not isfinite(v) for v in values):
        raise ValueError("Invalid vector")
    scale=max(abs(v) for v in values)
    if scale==0: raise ValueError("Zero vector")
    scaled=[v/scale for v in values]
    norm=sqrt(fsum(v*v for v in scaled))
    if scale<minimum_norm/norm: raise ValueError("Vector below norm floor")
    return [v/norm for v in scaled]

def unit_cosine(left,right,*,dimension):
    a=unit_vector(left,dimension=dimension)
    b=unit_vector(right,dimension=dimension)
    return max(-1.0,min(1.0,fsum(x*y for x,y in zip(a,b,strict=True))))
