"""Select the session or personal-token path without credential downgrade."""
from fastapi import Request,HTTPException
from urllib.parse import urlsplit
from .sanctum import _ability
def stateful_dependency(auth,tokens,*,origins,abilities,authorize):
    if isinstance(origins,str):raise ValueError("Origin collection required")
    allowed=frozenset(origins)
    for origin in allowed:
        p=urlsplit(origin)
        if p.scheme!="https" or not p.hostname or p.username or p.password or p.path or p.query or p.fragment:raise ValueError("Exact HTTPS origins required")
    wanted=frozenset(_ability(a) for a in abilities)
    if not allowed or not wanted or not callable(authorize):raise ValueError("Explicit policy required")
    bearer=tokens.require(*wanted)
    from .auth import User
    def dependency(request:Request):
        headers=request.headers.getlist("authorization")
        # An invalid Authorization header must never fall back to a session.
        if headers:
            user=bearer(request)
        else:
            origin=request.headers.getlist("origin")
            if len(origin)>1 or (origin and origin[0] not in allowed):raise HTTPException(403,"Origin denied")
            if request.headers.get("Sec-Fetch-Site") not in (None,"same-origin","same-site"):raise HTTPException(403,"Origin denied")
            if request.method not in ("GET","HEAD","OPTIONS") and not origin:raise HTTPException(403,"Origin required")
            uid=auth.sessions.current(request)
            with auth.db.transaction() as s:
                row=s.get(User,uid)
                if row is None:raise HTTPException(401,"Invalid session")
                user={"id":row.id,"email":row.email}
        if authorize(user,wanted) is not True:raise HTTPException(403,"Access denied")
        return user
    return dependency
