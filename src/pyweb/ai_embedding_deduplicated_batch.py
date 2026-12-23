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

def embedding_batch_plan(texts,*,maximum=128,max_bytes=65536):
    if isinstance(texts,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000 or type(max_bytes) is not int or not 1<=max_bytes<=1048576: raise ValueError("Invalid batch policy")
    rows=tuple(islice(texts,maximum+1))
    if len(rows)>maximum or any(not isinstance(t,str) or not t.strip() for t in rows): raise ValueError("Invalid texts")
    size=sum(len(t.encode("utf-8")) for t in rows)
    if size>max_bytes: raise ValueError("Byte budget exceeded")
    unique=tuple(dict.fromkeys(rows));indices={v:i for i,v in enumerate(unique)}
    return {"unique":unique,"indices":tuple(indices[t] for t in rows),"bytes":size}

def embedding_vector(vector,dimension):
    if type(dimension) is not int or not 1<=dimension<=8192 or not isinstance(vector,(tuple,list)) or len(vector)!=dimension or any(type(v) not in (int,float) or not isfinite(v) for v in vector): raise ValueError("Invalid embedding vector")
    return tuple(float(v) for v in vector)

def embedding_restore(vectors,indices,*,dimension):
    if not isinstance(vectors,(tuple,list)) or len(vectors)>1000 or not isinstance(indices,(tuple,list)) or len(indices)>1000 or any(type(i) is not int or not 0<=i<len(vectors) for i in indices): raise ValueError("Invalid embedding order")
    rows=tuple(embedding_vector(v,dimension) for v in vectors)
    return [list(rows[i]) for i in indices]

def embedding_batch_report(texts,**limits):
    row=embedding_batch_plan(texts,**limits)
    return {"inputs":len(row["indices"]),"unique":len(row["unique"]),"duplicates":len(row["indices"])-len(row["unique"]),"bytes":row["bytes"]}

def embedding_l2_normalize(vector,dimension):
    import math
    row=embedding_vector(vector,dimension);norm=math.hypot(*row)
    if not norm or not isfinite(norm): raise ValueError("Invalid vector norm")
    return [v/norm for v in row]

def embed_normalized(provider,texts,*,dimension,**options):
    return [embedding_l2_normalize(v,dimension) for v in embed_unique(provider,texts,dimension=dimension,**options)]

def embed_keyed(provider,entries,*,dimension,**options):
    if not isinstance(entries,dict) or len(entries)>1000 or any(not isinstance(k,str) or not k or len(k)>200 for k in entries): raise ValueError("Invalid keys")
    values=embed_unique(provider,list(entries.values()),dimension=dimension,**options)
    return dict(zip(entries,values,strict=True))

def embed_authorized(provider,entries,*,dimension,actor,authorize,**options):
    from .orm_tools import sync_call
    if not isinstance(entries,dict) or len(entries)>1000 or actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in entries): raise PermissionError("Embedding denied")
    return embed_keyed(provider,entries,dimension=dimension,**options)

def embedding_require_unit(vector,dimension,*,tolerance=1e-6):
    import math
    if type(tolerance) not in (int,float) or not isfinite(tolerance) or not 0<=tolerance<=.01: raise ValueError("Invalid tolerance")
    row=embedding_vector(vector,dimension)
    if abs(math.hypot(*row)-1)>tolerance: raise ValueError("Expected unit vector")
    return row

def embedding_batch_centroid(vectors,*,dimension,maximum=1000):
    import math
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid budget")
    rows=tuple(islice(vectors,maximum+1))
    if not 1<=len(rows)<=maximum: raise ValueError("Invalid vectors")
    rows=tuple(embedding_vector(v,dimension) for v in rows)
    return [math.fsum(column)/len(rows) for column in zip(*rows,strict=True)]
