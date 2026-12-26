from fastapi import APIRouter,Depends,HTTPException,Response,Request
from .accounts import AccountState
from .auth import User
def resend_router(auth,deliver):
    if not callable(deliver):raise TypeError("Delivery callback required")
    router=APIRouter(prefix="/auth/email",tags=["auth"])
    @router.post("/resend",status_code=202)
    def resend(request:Request,response:Response,user=Depends(auth.current_user)):
        uid=user["id"]
        if not auth.limiter.allow("verification-resend:"+str(uid)):raise HTTPException(429,"Too many attempts")
        issued=auth.accounts.issue_verification_for_user(uid,expected_email=user.get("email"))
        if issued:
            email,token=issued
            deliver(email,token)
        response.headers["Cache-Control"]="no-store"
        return {"accepted":True}
    return router

def resend_user_identity(user):
    from collections.abc import Mapping
    if not isinstance(user,Mapping) or type(user.get("id")) is not int or not 1<=user["id"]<2**63:raise HTTPException(401,"Invalid account")
    return user["id"]

def resend_rate_key(uid):
    if type(uid) is not int or not 1<=uid<2**63:raise ValueError("Invalid identity")
    return "verification-resend:"+str(uid)

def resend_rate_require(auth,uid):
    from .orm_tools import sync_call
    key=resend_rate_key(uid)
    try:allowed=sync_call(auth.limiter.allow,key)
    except Exception:raise HTTPException(503,"Verification unavailable",headers={"Cache-Control":"no-store"}) from None
    if allowed is not True:raise HTTPException(429,"Too many attempts",headers={"Cache-Control":"no-store"})
    return uid

def resend_account_status(auth,uid):
    from .mail_address_envelope import mailbox
    with auth.db.transaction() as s:
        account=s.get(User,uid);state=s.get(AccountState,uid)
        if account is None:raise HTTPException(401,"Invalid account",headers={"Cache-Control":"no-store"})
        return {"email":mailbox(account.email),"verified":bool(state and state.verified==1)}

def resend_issue_delivery(auth,uid,deliver):
    from .orm_tools import sync_call
    if not callable(deliver):raise TypeError("Expected delivery adapter")
    account=resend_account_status(auth,uid)
    if account["verified"]:return "already_verified"
    issued=auth.accounts.issue_verification_for_user(uid,expected_email=account["email"])
    if issued is None:return "already_verified"
    email,token=issued
    sync_call(deliver,email,token)
    return "dispatched"

def resend_execute(auth,user,deliver):
    uid=resend_rate_require(auth,resend_user_identity(user))
    return resend_issue_delivery(auth,uid,deliver)

def resend_public_response():
    from starlette.responses import JSONResponse
    return JSONResponse({"accepted":True},status_code=202,headers={"Cache-Control":"no-store","Vary":"Authorization, Cookie"})

def resend_policy_execute(auth,user,deliver,authorize):
    from .orm_tools import sync_call
    uid=resend_user_identity(user)
    if not callable(authorize) or sync_call(authorize,user) is not True:raise HTTPException(403,"Access denied",headers={"Cache-Control":"no-store"})
    resend_rate_require(auth,uid)
    return resend_issue_delivery(auth,uid,deliver)

def resend_checked_service(auth,deliver,authorize):
    if not callable(deliver) or not callable(authorize):raise TypeError("Expected callbacks")
    return lambda user:resend_policy_execute(auth,user,deliver,authorize)

def resend_checked_router(auth,deliver,authorize):
    service=resend_checked_service(auth,deliver,authorize);router=APIRouter(prefix="/auth/email",tags=["auth"])
    @router.post("/resend",status_code=202)
    def resend(user=Depends(auth.current_user)):
        service(user)
        return resend_public_response()
    return router
