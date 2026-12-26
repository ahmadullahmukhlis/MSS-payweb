"""Explicitly bounded alignment of collection rows."""
from itertools import islice,zip_longest
def _rows(values):
    rows=tuple(islice(values,100001))
    if len(rows)>100000: raise ValueError("Collection limit exceeded")
    return rows
def zip_strict(left,right):
    a,b=map(_rows,(left,right))
    if len(a)!=len(b): raise ValueError("Length mismatch")
    return tuple(zip(a,b))
def zip_shortest(left,right): return tuple(zip(_rows(left),_rows(right)))
def zip_padded(left,right,fill=None): return tuple(zip_longest(_rows(left),_rows(right),fillvalue=fill))
def unzip_pairs(values):
    rows=_rows(values)
    if any(not isinstance(v,(tuple,list)) or len(v)!=2 for v in rows): raise ValueError("Invalid pair")
    return tuple(v[0] for v in rows),tuple(v[1] for v in rows)
def zip_map(left,right,fn): return tuple(fn(a,b) for a,b in zip_strict(left,right))
def zip_equal(left,right): return all(a==b for a,b in zip_strict(left,right))
def zip_mismatches(left,right): return tuple(i for i,(a,b) in enumerate(zip_strict(left,right)) if a!=b)
def zip_dict(keys,values):
    rows=zip_strict(keys,values);result=dict(rows)
    if len(result)!=len(rows): raise ValueError("Duplicate keys")
    return result
def zip_filter(left,right,predicate): return tuple((a,b) for a,b in zip_strict(left,right) if predicate(a,b))
def zip_indexed(left,right): return tuple((i,a,b) for i,(a,b) in enumerate(zip_strict(left,right)))
