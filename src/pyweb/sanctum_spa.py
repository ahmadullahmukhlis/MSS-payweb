"""Select the session or personal-token path without credential downgrade."""
from fastapi import Request,HTTPException
from urllib.parse import urlsplit
from .sanctum import _ability_set
from .orm_tools import sync_call
from itertools import islice
import re
def stateful_dependency(auth,tokens,*,origins,abilities,authorize):
    if isinstance(origins,(str,bytes)):
        raise ValueError("Origin collection required")
    rows=tuple(islice(origins,101))
    if not 1<=len(rows)<=100:
        raise ValueError("Invalid origin inventory")
    for origin in rows:
        if not isinstance(origin,str) or not origin.isascii() or any(ord(c)<=32 or ord(c)==127 for c in origin):
            raise ValueError("Exact HTTPS origins required")
        p=urlsplit(origin)
        if (p.scheme!="https" or not p.hostname or p.username or p.password
                or p.path or p.query or p.fragment or "?" in origin or "#" in origin
                or not re.fullmatch(r"[A-Za-z0-9.:-]+|\\[[A-Fa-f0-9:]+\\](?::[0-9]+)?",p.netloc)
                or p.netloc.endswith(":") or p.port==0):
            raise ValueError("Exact HTTPS origins required")
    allowed=frozenset(rows)
    wanted=_ability_set(abilities)
    if not callable(authorize):raise ValueError("Explicit policy required")
    bearer=tokens.require(*wanted)
    from .auth import User
    def dependency(request:Request):
        headers=request.headers.getlist("authorization")
        # An invalid Authorization header must never fall back to a session.
        if headers:
            if len(headers)!=1:raise HTTPException(401,"Ambiguous authorization",headers={"Cache-Control":"no-store","WWW-Authenticate":"Bearer"})
            user=bearer(request)
        else:
            origin=request.headers.getlist("origin")
            if len(origin)>1 or (origin and origin[0] not in allowed):raise HTTPException(403,"Origin denied",headers={"Cache-Control":"no-store"})
            fetch_site=request.headers.getlist("sec-fetch-site")
            if len(fetch_site)>1 or (fetch_site and fetch_site[0] not in ("same-origin","same-site")):
                raise HTTPException(403,"Origin denied",headers={"Cache-Control":"no-store"})
            if request.method not in ("GET","HEAD","OPTIONS") and len(request.headers.getlist("x-csrf-token"))>1:
                raise HTTPException(403,"Ambiguous CSRF token",headers={"Cache-Control":"no-store"})
            if request.method not in ("GET","HEAD","OPTIONS") and not origin:raise HTTPException(403,"Origin required",headers={"Cache-Control":"no-store"})
            uid=auth.sessions.current(request)
            with auth.db.transaction() as s:
                row=s.get(User,uid)
                if row is None:raise HTTPException(401,"Invalid session",headers={"Cache-Control":"no-store"})
                user={"id":row.id,"email":row.email}
        if user is None or sync_call(authorize,user,wanted) is not True:raise HTTPException(403,"Access denied",headers={"Cache-Control":"no-store"})
        return user
    return dependency
