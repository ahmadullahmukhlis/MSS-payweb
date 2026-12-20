from urllib.parse import urlsplit
from itertools import islice
from fastapi import Request,HTTPException

def origin_guard(origins,*,allow_http=True):
    if type(allow_http) is not bool or isinstance(origins,(str,bytes)):raise ValueError("Invalid origin policy")
    def normalize(value):
        if not isinstance(value,str) or not 1<=len(value)<=2048 or any(ord(c)<33 or ord(c)>126 for c in value) or any(c in value for c in (chr(92),"?", "#")):raise ValueError("Invalid origin")
        p=urlsplit(value)
        if p.scheme not in (("http","https") if allow_http else ("https",)) or not p.hostname or p.username is not None or p.password is not None or p.path not in ("","/") or "%" in p.netloc or p.port==0 or p.netloc.endswith(":"):raise ValueError("Invalid origin")
        return (p.scheme,p.hostname.lower(),p.port if p.port is not None else (443 if p.scheme=="https" else 80))
    raw=tuple(islice(origins,101))
    if not 1<=len(raw)<=100:raise ValueError("Origin allowlist required")
    allowed=frozenset(normalize(o) for o in raw)
    async def check(request:Request):
        if request.method in ("GET","HEAD","OPTIONS"):return
        values=request.headers.getlist("origin")
        try:valid=len(values)==1 and normalize(values[0]) in allowed
        except ValueError:valid=False
        if not valid:raise HTTPException(403,"Origin not allowed")
    return check
