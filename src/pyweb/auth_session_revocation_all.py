from sqlalchemy import delete
from .auth import Token
from .security import BrowserSession

def revoke_all(session,user_id):
    if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid user identity")
    tokens=session.execute(delete(Token).where(Token.user_id==user_id)).rowcount
    sessions=session.execute(delete(BrowserSession).where(BrowserSession.user_id==user_id)).rowcount
    return {"tokens":tokens,"sessions":sessions}

def revocation_user_id(user_id):
    if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid account identity")
    return user_id

def revocation_counts(session,user_id):
    from sqlalchemy import select,func
    user_id=revocation_user_id(user_id)
    return {"tokens":session.scalar(select(func.count()).select_from(Token).where(Token.user_id==user_id)),"sessions":session.scalar(select(func.count()).select_from(BrowserSession).where(BrowserSession.user_id==user_id))}

def revocation_authorize(actor,user_id,authorize):
    from .orm_tools import sync_call
    user_id=revocation_user_id(user_id)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,user_id) is not True:raise PermissionError("Revocation denied")
    return user_id

def revocation_preview(db,user_id,*,actor,authorize):
    uid=revocation_authorize(actor,user_id,authorize)
    with db.transaction() as s:return {"user_id":uid,**revocation_counts(s,uid)}

def revocation_apply(db,user_id,*,actor,authorize,confirmed=False,audit=None):
    from .orm_tools import sync_call
    uid=revocation_authorize(actor,user_id,authorize)
    if confirmed is not True:raise PermissionError("Explicit confirmation required")
    if audit is not None and not callable(audit):raise TypeError("Expected audit callback")
    with db.transaction() as s:
        result=revoke_all(s,uid)
        if audit is not None:sync_call(audit,s,uid,dict(result))
        return result

def revocation_self_policy(actor,user_id):
    from collections.abc import Mapping
    return isinstance(actor,Mapping) and type(actor.get("id")) is int and actor["id"]==user_id

def revocation_self_preview(db,actor):
    if not isinstance(actor,dict):raise PermissionError("Authentication required")
    return revocation_preview(db,actor.get("id"),actor=actor,authorize=revocation_self_policy)

def revocation_self_apply(db,actor,*,confirm,reverify,audit=None):
    from .orm_tools import sync_call
    if confirm is not True:raise PermissionError("Explicit confirmation required")
    if not isinstance(actor,dict) or not callable(reverify):raise PermissionError("Fresh authentication required")
    uid=revocation_user_id(actor.get("id"))
    if sync_call(reverify,actor) is not True:raise PermissionError("Fresh authentication required")
    return revocation_apply(db,uid,actor=actor,authorize=revocation_self_policy,confirmed=confirm,audit=audit)

def revocation_self_router(auth,reverify,*,audit=None):
    from fastapi import APIRouter,Depends,HTTPException,Response
    router=APIRouter(prefix="/auth/sessions")
    @router.get("/revoke-all-preview")
    def preview(response:Response,user=Depends(auth.current_user)):
        response.headers["Cache-Control"]="no-store"
        return revocation_self_preview(auth.db,user)
    @router.post("/revoke-all-confirmed")
    def execute(response:Response,body:dict,user=Depends(auth.current_user)):
        if set(body)!={"confirm"} or body["confirm"] is not True:raise HTTPException(400,"Confirmation required")
        try:result=revocation_self_apply(auth.db,user,confirm=True,reverify=reverify,audit=audit)
        except PermissionError:raise HTTPException(403,"Fresh authentication required") from None
        response.headers["Cache-Control"]="no-store"
        return result
    return router

def revocation_result_total(result):
    if not isinstance(result,dict) or set(result)!={"tokens","sessions"} or any(type(v) is not int or v<0 for v in result.values()):raise ValueError("Invalid revocation result")
    return result["tokens"]+result["sessions"]
