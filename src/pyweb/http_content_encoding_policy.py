import re

def content_encodings(value, *, supported=("gzip","br","identity")):
    from itertools import islice
    if isinstance(supported,(str,bytes)):raise ValueError('Invalid encoding registry')
    supported=tuple(islice(supported,33))
    if len(supported)>32 or any(not isinstance(item,str) or not re.fullmatch(r'[a-z0-9_-]+',item) for item in supported):raise ValueError('Invalid encoding registry')
    if not isinstance(value,str) or len(value)>1024: raise ValueError("Invalid encoding header")
    if not value.strip(): return ()
    result=tuple(x.strip().lower() for x in value.split(","))
    if any(not re.fullmatch(r"[a-z0-9_-]+",x) or x not in supported for x in result):
        raise ValueError("Unsupported encoding")
    if len(result)>16:raise ValueError('Too many encodings')
    if "identity" in result and len(result)>1: raise ValueError("Invalid identity combination")
    return result
