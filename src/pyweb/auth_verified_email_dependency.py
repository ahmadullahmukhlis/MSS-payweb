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
