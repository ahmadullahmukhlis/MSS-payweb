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

def object_identity(value):
    if type(value) is not int or not 1<=value<2**63: raise ValueError("Invalid object identity")
    return value

def object_access(session,identity,user,loader,policy,*,conceal=True):
    from .orm_tools import sync_call
    if not callable(loader) or not callable(policy) or type(conceal) is not bool: raise ValueError("Invalid policy")
    if user is None: raise HTTPException(401,"Authentication required",headers={"Cache-Control":"no-store"})
    obj=sync_call(loader,session,object_identity(identity))
    if obj is None: raise HTTPException(404,"Object unavailable",headers={"Cache-Control":"no-store"})
    if sync_call(policy,user,obj) is not True: raise HTTPException(404 if conceal else 403,"Object unavailable",headers={"Cache-Control":"no-store"})
    return obj

def object_access_project(session,identity,user,loader,policy,project,*,conceal=True):
    from .orm_tools import sync_call
    if not callable(project): raise TypeError("Projection required")
    return sync_call(project,object_access(session,identity,user,loader,policy,conceal=conceal))

def object_project_dependency(auth,loader,policy,project,*,conceal=True):
    if not all(callable(v) for v in (loader,policy,project)) or type(conceal) is not bool: raise ValueError("Invalid policy")
    def dependency(id:int,user=Depends(auth.current_user)):
        with auth.db.transaction() as session: return object_access_project(session,id,user,loader,policy,project,conceal=conceal)
    return dependency

def object_identity_batch(identities,*,maximum=100):
    from itertools import islice
    if isinstance(identities,(str,bytes)) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid batch")
    rows=tuple(islice(identities,maximum+1))
    if not 1<=len(rows)<=maximum or len(set(rows))!=len(rows): raise ValueError("Invalid batch identities")
    return tuple(object_identity(v) for v in rows)

def object_access_batch(session,identities,user,loader,policy,*,conceal=True,maximum=100):
    rows=object_identity_batch(identities,maximum=maximum)
    return tuple(object_access(session,i,user,loader,policy,conceal=conceal) for i in rows)

def object_project_batch(session,identities,user,loader,policy,project,**options):
    from .orm_tools import sync_call
    if not callable(project): raise TypeError("Projection required")
    objects=object_access_batch(session,identities,user,loader,policy,**options)
    return tuple(sync_call(project,obj) for obj in objects)

def object_policy_all(*policies):
    from .orm_tools import sync_call
    if not 1<=len(policies)<=32 or any(not callable(p) for p in policies): raise ValueError("Invalid policies")
    return lambda user,obj:all(sync_call(p,user,obj) is True for p in policies)

def object_policy_any(*policies):
    from .orm_tools import sync_call
    if not 1<=len(policies)<=32 or any(not callable(p) for p in policies): raise ValueError("Invalid policies")
    return lambda user,obj:any(sync_call(p,user,obj) is True for p in policies)

def object_owner_policy(owner_field,*,actor_field='id'):
    from collections.abc import Mapping
    if any(not isinstance(v,str) or not v or v.startswith("_") for v in (owner_field,actor_field)): raise ValueError("Invalid field")
    def policy(user,obj):
        a=user.get(actor_field) if isinstance(user,Mapping) else getattr(user,actor_field,None)
        b=obj.get(owner_field) if isinstance(obj,Mapping) else getattr(obj,owner_field,None)
        return a is not None and type(a) is type(b) and a==b
    return policy
