"""Bounded deterministic chunk planning for collection consumers."""
from itertools import islice
def _rows(values):
    rows=tuple(islice(values,100001))
    if len(rows)>100000: raise ValueError("Input limit exceeded")
    return rows
def _size(size):
    if type(size) is not int or not 1<=size<=100000: raise ValueError("Invalid chunk size")
    return size
def chunks(values,size):
    rows=_rows(values);size=_size(size)
    return tuple(rows[i:i+size] for i in range(0,len(rows),size))
def chunk_count(length,size):
    if type(length) is not int or not 0<=length<=100000: raise ValueError("Invalid length")
    size=_size(size)
    return (length+size-1)//size
def chunk_bounds(length,size):
    count=chunk_count(length,size)
    return tuple((i*size,min((i+1)*size,length)) for i in range(count))
def chunk_at(values,size,index):
    rows=_rows(values);size=_size(size)
    if type(index) is not int or not 0<=index<chunk_count(len(rows),size): raise IndexError(index)
    return rows[index*size:(index+1)*size]
def chunk_map(values,size,fn): return tuple(fn(row) for row in chunks(values,size))
def chunk_full(values,size): return tuple(row for row in chunks(values,size) if len(row)==size)
def chunk_tail(values,size):
    rows=chunks(values,size)
    return rows[-1] if rows and len(rows[-1])<size else ()
def chunk_index(position,size):
    if type(position) is not int or not 0<=position<100000: raise ValueError("Invalid position")
    return divmod(position,_size(size))
def chunk_flatten(groups):
    result=[]
    for group in _rows(groups):
        room=100000-len(result)
        rows=tuple(islice(group,room+1))
        if len(rows)>room: raise ValueError("Output limit exceeded")
        result.extend(rows)
    return tuple(result)
def chunk_balanced(values,parts):
    rows=_rows(values)
    if type(parts) is not int or not 1<=parts<=1000: raise ValueError("Invalid part count")
    q,r=divmod(len(rows),parts)
    out=[];offset=0
    for i in range(parts):
        n=q+(i<r);out.append(rows[offset:offset+n]);offset+=n
    return tuple(out)
