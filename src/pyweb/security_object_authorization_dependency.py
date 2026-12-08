from fastapi import Depends,HTTPException

def authorized_object(auth,loader,policy,*,conceal=True):
    if not callable(loader) or not callable(policy):raise TypeError("Loader and policy required")
    def dependency(id:int,user=Depends(auth.current_user)):
        with auth.db.transaction() as session:
            obj=loader(session,id)
            if obj is None:raise HTTPException(404,"Object not found")
            if policy(user,obj) is not True:raise HTTPException(404 if conceal else 403,"Object unavailable")
            return obj
    return dependency
