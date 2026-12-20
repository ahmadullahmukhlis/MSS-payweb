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

def validate_names(names):
    import re
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not isinstance(n,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",n) for n in names):
        raise ValueError("Invalid protected cookies")
    return tuple(dict.fromkeys(names))

def cookie_entries(headers,*,max_bytes=8192,max_entries=100):
    if type(max_bytes) is not int or not 1<=max_bytes<=65536 or type(max_entries) is not int or not 1<=max_entries<=1000:
        raise ValueError("Invalid cookie budget")
    if not isinstance(headers,(list,tuple)) or any(not isinstance(h,str) or not h.isascii() for h in headers) or sum(map(len,headers))>max_bytes:
        raise ValueError("Invalid cookie headers")
    entries=[]
    for h in headers:
        for item in h.split(";"):
            name,sep,value=item.strip().partition("=")
            if not sep or not name or name!=name.strip() or any(ord(c)<33 or ord(c)>126 for c in name):
                raise ValueError("Malformed cookie")
            entries.append((name,value))
            if len(entries)>max_entries:raise ValueError("Cookie budget exceeded")
    return tuple(entries)

def cookie_counts(entries,names):
    from collections import Counter
    names=set(validate_names(names))
    return dict(Counter(n for n,v in entries if n in names))

def duplicate_cookies(entries,names):
    return tuple(sorted(n for n,c in cookie_counts(entries,names).items() if c>1))

def protected_value(value):
    if not isinstance(value,str) or not 1<=len(value)<=2048 or any(not (ord(c)==33 or 35<=ord(c)<=43 or 45<=ord(c)<=58 or 60<=ord(c)<=91 or 93<=ord(c)<=126) for c in value):
        raise ValueError("Invalid protected cookie")
    return value

def protected_cookies(headers,names,**limits):
    names=validate_names(names);entries=cookie_entries(headers,**limits)
    if duplicate_cookies(entries,names):raise ValueError("Ambiguous cookie")
    return {n:protected_value(v) for n,v in entries if n in names}

def require_cookies(headers,names,**limits):
    names=validate_names(names);rows=protected_cookies(headers,names,**limits)
    if set(rows)!=set(names):raise ValueError("Missing protected cookie")
    return rows

def cookie_report(headers,names,**limits):
    entries=cookie_entries(headers,**limits);counts=cookie_counts(entries,names)
    return {"present":tuple(sorted(counts)),"duplicates":duplicate_cookies(entries,names),"entries":len(entries)}

def strict_cookie_guard(*names,required=False,**limits):
    names=validate_names(names)
    if type(required) is not bool:raise ValueError("Invalid requirement")
    cookie_entries([],**limits)
    async def check(request:Request):
        try:
            fn=require_cookies if required else protected_cookies
            fn(request.headers.getlist("cookie"),names,**limits)
        except ValueError:
            raise HTTPException(400,"Invalid protected cookie") from None
    return check

def read_protected_cookie(request,name,**limits):
    try:return protected_cookies(request.headers.getlist("cookie"),[name],**limits).get(name)
    except ValueError:raise HTTPException(400,"Invalid protected cookie") from None
