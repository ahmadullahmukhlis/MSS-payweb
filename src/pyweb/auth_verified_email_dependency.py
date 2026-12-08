from fastapi import Depends,HTTPException
from .accounts import AccountState

def verified_user(auth):
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            state=s.get(AccountState,user["id"])
            if state is None or state.verified!=1:raise HTTPException(403,"Verified email required")
        return user
    return dependency
