from fastapi import Depends,HTTPException

def audited_authorization(auth,policy,record,*,action):
    if not isinstance(action,str) or not action or not callable(policy) or not callable(record):raise ValueError("Invalid audit configuration")
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            allowed=policy(s,user) is True
        if not allowed:
            record({"user_id":user["id"],"action":action,"result":"denied"})
            raise HTTPException(403,"Access denied")
        return user
    return dependency
