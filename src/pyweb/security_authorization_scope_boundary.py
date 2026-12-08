from fastapi import Depends,HTTPException
def require_scopes(auth,load_scopes,*required):
    expected=frozenset(required)
    if not expected or not all(isinstance(x,str) and x for x in expected):raise ValueError("Scopes required")
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            actual=frozenset(load_scopes(s,user))
            if not expected<=actual:raise HTTPException(403,"Insufficient permissions")
        return user
    return dependency
