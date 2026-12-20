"""Compute deterministic fingerprints for bounded text/vector inventories."""
import hashlib
import json
from math import isfinite
from itertools import islice

def embedding_digest(records,*,dimension,maximum=1000,max_bytes=1048576):
    if any(type(v) is not int for v in (dimension,maximum,max_bytes)) or not 1<=dimension<=8192 or not 1<=maximum<=10000 or not 1<=max_bytes<=16777216:
        raise ValueError("Invalid embedding inventory policy")
    rows=list(islice(records,maximum+1))
    if len(rows)>maximum: raise ValueError("Inventory count exceeded")
    prepared={}
    used=0
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","text","vector"} or not isinstance(row["id"],str) or not 1<=len(row["id"])<=256 or row["id"] in prepared or not isinstance(row["text"],str) or not isinstance(row["vector"],(list,tuple)) or len(row["vector"])!=dimension or any(type(v) not in (int,float) or not isfinite(v) for v in row["vector"]):
            raise ValueError("Invalid embedding record")
        raw=json.dumps([row["id"],row["text"],list(row["vector"])],ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
        used+=len(raw)
        if used>max_bytes: raise ValueError("Inventory byte budget exceeded")
        prepared[row["id"]]=raw
    digest=hashlib.sha256(("pyweb:embedding:v1:"+str(dimension)+"\n").encode())
    for key in sorted(prepared): digest.update(prepared[key]+b"\n")
    return {"sha256":digest.hexdigest(),"count":len(prepared),"dimension":dimension}


def verify_embedding_digest(records,expected,*,dimension,maximum=1000,max_bytes=1048576):
    """Verify a trusted manifest against the supplied inventory; never return text."""
    import hmac
    import re
    if (not isinstance(expected,dict) or set(expected)!={"sha256","count","dimension"}
        or not isinstance(expected["sha256"],str) or not re.fullmatch(r"[0-9a-f]{64}",expected["sha256"])
        or type(expected["count"]) is not int or not 0<=expected["count"]<=10000
        or type(expected["dimension"]) is not int or expected["dimension"]!=dimension):
        raise ValueError("Invalid embedding manifest")
    actual=embedding_digest(records,dimension=dimension,maximum=maximum,max_bytes=max_bytes)
    if actual["count"]!=expected["count"] or not hmac.compare_digest(actual["sha256"],expected["sha256"]):
        raise ValueError("Embedding inventory mismatch")
    return actual
