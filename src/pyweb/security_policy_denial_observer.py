from fastapi import Depends,HTTPException

def audited_authorization(auth,policy,record,*,action,isolate_observer=False):
    if not isinstance(action,str) or not 1<=len(action)<=200 or not action.strip() or any(ord(c)<32 or ord(c)==127 for c in action) or not callable(policy) or not callable(record) or type(isolate_observer) is not bool:raise ValueError("Invalid audit configuration")
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            allowed=policy(s,user) is True
        if not allowed:
            try:record({"user_id":user["id"],"action":action,"result":"denied"})
            except Exception:
                if not isolate_observer:raise
            raise HTTPException(403,"Access denied")
        return user
    return dependency
