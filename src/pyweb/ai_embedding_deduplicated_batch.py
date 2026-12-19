"""Embed identical texts once per bounded batch and restore input order."""
from itertools import islice
from math import isfinite

def embed_unique(provider,texts,*,dimension,maximum=128,max_bytes=65536):
    if not callable(provider) or any(type(x) is not int for x in (dimension,maximum,max_bytes)) or not 1<=dimension<=8192 or not 1<=maximum<=1000 or not 1<=max_bytes<=1048576:
        raise ValueError("Invalid embedding budget")
    rows=list(islice(texts,maximum+1))
    if len(rows)>maximum or any(not isinstance(t,str) or not t.strip() for t in rows):
        raise ValueError("Invalid embedding inputs")
    if sum(len(t.encode("utf-8")) for t in rows)>max_bytes:
        raise ValueError("Embedding input budget exceeded")
    if not rows: return []
    unique=list(dict.fromkeys(rows))
    values=list(islice(provider(unique),len(unique)+1))
    if len(values)!=len(unique): raise ValueError("Embedding count mismatch")
    result={}
    for text,vector in zip(unique,values,strict=True):
        if not isinstance(vector,(list,tuple)) or len(vector)!=dimension or any(type(v) not in (int,float) or not isfinite(v) for v in vector):
            raise ValueError("Invalid embedding vector")
        result[text]=tuple(vector)
    return [list(result[t]) for t in rows]
