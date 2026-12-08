from urllib.parse import urlsplit
from fastapi import Request,HTTPException

def origin_guard(origins):
    def normalize(value):
        p=urlsplit(value)
        if p.scheme not in ("http","https") or not p.hostname or p.username or p.password or p.path not in ("","/") or p.query or p.fragment:raise ValueError("Invalid origin")
        return (p.scheme,p.hostname.lower(),p.port or (443 if p.scheme=="https" else 80))
    allowed=frozenset(normalize(o) for o in origins)
    if not allowed:raise ValueError("Origin allowlist required")
    async def check(request:Request):
        if request.method in ("GET","HEAD","OPTIONS"):return
        values=request.headers.getlist("origin")
        try:valid=len(values)==1 and normalize(values[0]) in allowed
        except ValueError:valid=False
        if not valid:raise HTTPException(403,"Origin not allowed")
    return check
