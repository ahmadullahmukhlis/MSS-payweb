"""Embed identical texts once per bounded batch and restore input order."""
from itertools import islice
from math import isfinite

def embed_unique(provider,texts,*,dimension,maximum=128,max_bytes=65536,batch_size=None):
    if not callable(provider) or any(type(x) is not int for x in (dimension,maximum,max_bytes)) or not 1<=dimension<=8192 or not 1<=maximum<=1000 or not 1<=max_bytes<=1048576:
        raise ValueError("Invalid embedding budget")
    if batch_size is None: batch_size=maximum
    if type(batch_size) is not int or not 1<=batch_size<=1000:
        raise ValueError("Invalid provider batch size")
    rows=list(islice(texts,maximum+1))
    if len(rows)>maximum or any(not isinstance(t,str) or not t.strip() for t in rows):
        raise ValueError("Invalid embedding inputs")
    if sum(len(t.encode("utf-8")) for t in rows)>max_bytes:
        raise ValueError("Embedding input budget exceeded")
    if not rows: return []
    unique=list(dict.fromkeys(rows))
    result={}
    for start in range(0,len(unique),batch_size):
        chunk=unique[start:start+batch_size]
        values=list(islice(provider(chunk[:]),len(chunk)+1))
        if len(values)!=len(chunk): raise ValueError("Embedding count mismatch")
        for text,vector in zip(chunk,values,strict=True):
            if not isinstance(vector,(list,tuple)) or len(vector)!=dimension or any(type(v) not in (int,float) or not isfinite(v) for v in vector):
                raise ValueError("Invalid embedding vector")
            result[text]=tuple(vector)
    return [list(result[t]) for t in rows]
