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


def vector_values(vector,*,dimension):
    if type(dimension) is not int or not 1<=dimension<=8192: raise ValueError('Invalid dimension')
    rows=tuple(islice(vector,dimension+1))
    if len(rows)!=dimension or any(type(v) not in (float,int) or not isfinite(v) for v in rows): raise ValueError('Invalid vector')
    return rows


def vector_norm(vector,*,dimension):
    from math import hypot
    return hypot(*vector_values(vector,dimension=dimension))


def vector_dot(left,right,*,dimension):
    a,b=map(lambda v:vector_values(v,dimension=dimension),(left,right));result=fsum(x*y for x,y in zip(a,b))
    if not isfinite(result): raise ValueError('Dot product overflow')
    return result


def euclidean_distance(left,right,*,dimension):
    from math import dist
    a,b=map(lambda v:vector_values(v,dimension=dimension),(left,right));result=dist(a,b)
    if not isfinite(result): raise ValueError('Distance overflow')
    return result


def cosine_distance(left,right,*,dimension):
    return 1-unit_cosine(left,right,dimension=dimension)


def vector_centroid(vectors,*,dimension,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid vector budget')
    rows=tuple(islice(vectors,maximum+1))
    if not 1<=len(rows)<=maximum: raise ValueError('Invalid vector inventory')
    rows=[vector_values(v,dimension=dimension) for v in rows]
    return [fsum(v/len(rows) for v in column) for column in zip(*rows)]


def normalized_centroid(vectors,*,dimension,maximum=1000):
    return unit_vector(vector_centroid(vectors,dimension=dimension,maximum=maximum),dimension=dimension)


def normalize_batch(vectors,*,dimension,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid vector budget')
    rows=tuple(islice(vectors,maximum+1))
    if len(rows)>maximum: raise ValueError('Vector budget exceeded')
    return tuple(unit_vector(v,dimension=dimension) for v in rows)


def cosine_ranking(query,records,*,dimension,limit=10):
    if not isinstance(records,dict) or len(records)>10000 or any(not isinstance(k,str) or not k for k in records) or type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid ranking policy')
    a=unit_vector(query,dimension=dimension);rows=[]
    for key,vector in records.items():
        b=unit_vector(vector,dimension=dimension);rows.append((key,max(-1,min(1,fsum(x*y for x,y in zip(a,b))))))
    return tuple(sorted(rows,key=lambda row:(-row[1],row[0]))[:limit])


def is_unit_vector(vector,*,dimension,tolerance=1e-9):
    if type(tolerance) not in (int,float) or not isfinite(tolerance) or not 0<=tolerance<=.01: raise ValueError('Invalid tolerance')
    return abs(vector_norm(vector,dimension=dimension)-1)<=tolerance
