from fastapi import Depends,HTTPException
from .accounts import AccountState

def verified_user(auth):
    def dependency(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            state=s.get(AccountState,user["id"])
            if state is None or state.verified!=1:raise HTTPException(403,"Verified email required")
        return user
    return dependency


def verification_user_id(user):
    from collections.abc import Mapping
    if not isinstance(user,Mapping) or type(user.get('id')) is not int or not 1<=user['id']<2**63: raise ValueError('Invalid authenticated identity')
    return user['id']


def verification_status(auth,user_id):
    if type(user_id) is not int or not 1<=user_id<2**63: raise ValueError('Invalid account')
    with auth.db.transaction() as session:
        state=session.get(AccountState,user_id)
        return state is not None and state.verified==1


def verification_require(auth,user):
    try: uid=verification_user_id(user)
    except ValueError: raise HTTPException(403,'Verified email required',headers={'Cache-Control':'no-store'}) from None
    if not verification_status(auth,uid): raise HTTPException(403,'Verified email required',headers={'Cache-Control':'no-store'})
    return user


def verification_dependency(auth):
    def dependency(user=Depends(auth.current_user)):
        return verification_require(auth,user)
    return dependency


def verification_status_dependency(auth):
    def dependency(user=Depends(auth.current_user)):
        return {'verified':verification_status(auth,verification_user_id(user))}
    return dependency


def verification_status_router(auth):
    from fastapi import APIRouter,Response
    router=APIRouter(prefix='/auth/email',tags=['auth'])
    @router.get('/verification-status')
    def status(response:Response,user=Depends(auth.current_user)):
        response.headers['Cache-Control']='no-store';response.headers['Vary']='Authorization, Cookie'
        return {'verified':verification_status(auth,verification_user_id(user))}
    return router


def verification_authorized_status(auth,actor,target,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor,target) is not True: raise PermissionError('Account inspection denied')
    return verification_status(auth,target)


def verification_protected_handler(auth,handler):
    from .orm_tools import sync_call
    if not callable(handler): raise TypeError('Expected handler')
    def protected(user,*args,**kwargs): return sync_call(handler,verification_require(auth,user),*args,**kwargs)
    return protected


def verification_with_policy(auth,authorize):
    from .orm_tools import sync_call
    if not callable(authorize): raise TypeError('Expected policy')
    def dependency(user=Depends(auth.current_user)):
        principal=verification_require(auth,user)
        if sync_call(authorize,principal) is not True: raise HTTPException(403,'Access denied',headers={'Cache-Control':'no-store'})
        return principal
    return dependency


def verification_private_response(auth,user):
    from starlette.responses import JSONResponse
    return JSONResponse({'verified':verification_status(auth,verification_user_id(user))},headers={'Cache-Control':'no-store','Vary':'Authorization, Cookie'})

def verification_identity_batch(ids):
    if not isinstance(ids,(tuple,list)) or not 1<=len(ids)<=100 or any(type(v) is not int or not 1<=v<2**63 for v in ids) or len(set(ids))!=len(ids):raise ValueError("Invalid account selection")
    return tuple(ids)

def verification_status_batch(auth,ids):
    from sqlalchemy import select
    ids=verification_identity_batch(ids)
    with auth.db.transaction() as s:
        rows=s.execute(select(AccountState.user_id,AccountState.verified).where(AccountState.user_id.in_(ids))).all()
    actual=dict(rows)
    return {k:actual.get(k)==1 for k in ids}

def verification_batch_authorized(auth,ids,*,actor,authorize):
    from .orm_tools import sync_call
    rows=verification_identity_batch(ids)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in rows):raise PermissionError("Account inspection denied")
    return verification_status_batch(auth,rows)

def verification_batch_report(statuses):
    if not isinstance(statuses,dict) or any(type(v) is not bool for v in statuses.values()):raise ValueError("Invalid status")
    return {"verified":tuple(k for k,v in statuses.items() if v),"unverified":tuple(k for k,v in statuses.items() if not v)}

def verification_batch_require(statuses):
    report=verification_batch_report(statuses)
    if report["unverified"]:raise PermissionError("Verified accounts required")
    return report

def verification_batch_changes(previous,current):
    if previous.keys()!=current.keys():raise ValueError("Account selection changed")
    verification_batch_report(previous);verification_batch_report(current)
    return {"verified":tuple(k for k in current if current[k] and not previous[k]),"unverified":tuple(k for k in current if previous[k] and not current[k])}

def verification_batch_response(auth,ids,*,actor,authorize):
    from starlette.responses import JSONResponse
    statuses=verification_batch_authorized(auth,ids,actor=actor,authorize=authorize)
    return JSONResponse(verification_batch_report(statuses),headers={"Cache-Control":"no-store","Vary":"Authorization, Cookie"})

def verification_require_target(auth,user,target,authorize):
    from .orm_tools import sync_call
    principal=verification_require(auth,user)
    if not callable(authorize) or sync_call(authorize,principal,target) is not True:raise HTTPException(403,"Access denied",headers={"Cache-Control":"no-store"})
    return principal

def verification_target_handler(auth,handler,authorize):
    from .orm_tools import sync_call
    if not callable(handler) or not callable(authorize):raise TypeError("Expected callbacks")
    return lambda user,target:sync_call(handler,verification_require_target(auth,user,target,authorize),target)

def verification_batch_service(auth,authorize):
    if not callable(authorize):raise TypeError("Expected policy")
    return lambda actor,ids:verification_batch_authorized(auth,ids,actor=actor,authorize=authorize)
