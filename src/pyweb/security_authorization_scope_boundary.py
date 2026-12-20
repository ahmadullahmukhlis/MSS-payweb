from fastapi import Depends,HTTPException
from itertools import islice

def _scopes(values):
    if isinstance(values,(str,bytes)):raise ValueError("Expected scope collection")
    raw=tuple(islice(values,257))
    if len(raw)>256 or any(not isinstance(x,str) or not 1<=len(x)<=256 or any(ord(c)<33 or ord(c)>126 for c in x) for x in raw):raise ValueError("Invalid scope inventory")
    return frozenset(raw)

def require_scopes(auth,load_scopes,*required):
    expected=_scopes(required)
    if not expected or not callable(load_scopes):raise ValueError("Scopes required")
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            try:actual=_scopes(load_scopes(s,user))
            except (TypeError,ValueError):raise HTTPException(403,"Insufficient permissions") from None
            if not expected<=actual:raise HTTPException(403,"Insufficient permissions")
        return user
    return dependency
