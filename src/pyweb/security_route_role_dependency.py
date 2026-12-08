from fastapi import Depends,HTTPException
def require_role(auth,load_roles,*roles):
    required=frozenset(roles)
    if not required or not all(isinstance(r,str) and r for r in required):raise ValueError("Roles required")
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            if not required.intersection(load_roles(s,user)):raise HTTPException(403,"Role required")
        return user
    return dependency
