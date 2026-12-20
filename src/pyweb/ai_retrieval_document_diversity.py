"""Select ranked authorized hits with deterministic per-document quotas."""
from itertools import islice
from math import isfinite
def _valid_identity(value):
    return isinstance(value,str) and 1<=len(value)<=256 and bool(value.strip()) and value.isprintable()

def diverse_hits(hits,*,limit=5,per_document=1,threshold=-1,maximum=1000):
    if any(type(v) is not int for v in (limit,per_document,maximum)) or not 1<=per_document<=limit<=100 or not limit<=maximum<=10000 or type(threshold) not in (int,float) or not isfinite(threshold) or not -1<=threshold<=1:
        raise ValueError("Invalid retrieval policy")
    rows=list(islice(hits,maximum+1))
    if len(rows)>maximum: raise ValueError("Retrieval inventory exceeded")
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or not _valid_identity(row.get("id")) or row["id"] in seen or not _valid_identity(row.get("document")) or type(row.get("score")) not in (int,float) or not isfinite(row["score"]) or not -1<=row["score"]<=1:
            raise ValueError("Invalid retrieval hit")
        seen.add(row["id"])
    result=[];counts={}
    for row in sorted(rows,key=lambda r:(-r["score"],r["id"])):
        if row["score"]<threshold: continue
        doc=row["document"]
        if counts.get(doc,0)>=per_document: continue
        result.append(dict(row));counts[doc]=counts.get(doc,0)+1
        if len(result)==limit: break
    return result
