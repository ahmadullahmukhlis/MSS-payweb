import re

def content_encodings(value, *, supported=("gzip","br","identity")):
    if not isinstance(value,str) or len(value)>1024: raise ValueError("Invalid encoding header")
    if not value.strip(): return ()
    result=tuple(x.strip().lower() for x in value.split(","))
    if any(not re.fullmatch(r"[a-z0-9_-]+",x) or x not in supported for x in result):
        raise ValueError("Unsupported encoding")
    if "identity" in result and len(result)>1: raise ValueError("Invalid identity combination")
    return result
