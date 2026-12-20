from fastapi import Request,HTTPException
import re

def cookie_guard(*names,max_cookie_bytes=16384):
    if type(max_cookie_bytes) is not int or not 1<=max_cookie_bytes<=1048576 or not 1<=len(names)<=128 or any(not isinstance(n,str) or not re.fullmatch(r"[!#$%&'*+.^_\x60|~0-9A-Za-z-]{1,256}",n) for n in names):raise ValueError("Invalid cookie policy")
    protected=frozenset(names)
    async def check(request:Request):
        seen=set()
        headers=request.headers.getlist("cookie")
        if sum(len(header.encode("latin-1")) for header in headers)>max_cookie_bytes:raise HTTPException(400,"Cookie budget exceeded")
        for header in headers:
            for entry in header.split(";"):
                name,sep,value=entry.strip().partition("=")
                normalized=name.strip()
                if sep and normalized in protected:
                    if name!=normalized or normalized in seen:raise HTTPException(400,"Ambiguous cookie")
                    seen.add(normalized)
    return check
