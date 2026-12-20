from fastapi import APIRouter,Depends,Response
from .accounts import AccountState
from .recovery import RecoveryCodes

def status_router(auth,*,include_recovery_ready=False):
    if type(include_recovery_ready) is not bool:raise ValueError("Invalid MFA status policy")
    router=APIRouter(prefix="/auth/mfa",tags=["auth"])
    @router.get("/status")
    def status(response:Response,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            state=s.get(AccountState,user["id"])
            enabled=bool(state and state.mfa_secret)
            remaining=RecoveryCodes.count(s,user["id"]) if enabled else 0
        result={"enabled":enabled,"recovery_codes_remaining":remaining}
        if include_recovery_ready:result["recovery_ready"]=enabled and remaining>0
        response.headers["Cache-Control"]="no-store"
        response.headers["Pragma"]="no-cache"
        response.headers["Vary"]="Authorization"
        return result
    return router

def validate_user_id(uid):
    if type(uid) is not int or not 1<=uid<2**63:raise ValueError("Invalid account")
    return uid

def validate_recovery_count(count):
    if type(count) is not int or count<0:raise ValueError("Invalid recovery count")
    return count

def mfa_snapshot(auth,uid):
    validate_user_id(uid)
    with auth.db.transaction() as s:
        row=s.get(AccountState,uid);enabled=bool(row and row.mfa_secret)
        count=validate_recovery_count(RecoveryCodes.count(s,uid)) if enabled else 0
    return {"enabled":enabled,"recovery_codes_remaining":count}

def validate_minimum(minimum):
    if type(minimum) is not int or not 1<=minimum<=20:raise ValueError("Invalid recovery threshold")
    return minimum

def recovery_readiness(snapshot,*,minimum=2):
    validate_minimum(minimum);count=validate_recovery_count(snapshot["recovery_codes_remaining"])
    if type(snapshot["enabled"]) is not bool or (not snapshot["enabled"] and count):raise ValueError("Invalid MFA state")
    if not snapshot["enabled"]:return "not_enrolled"
    if count==0:return "exhausted"
    return "low" if count<minimum else "ready"

def recovery_deficit(snapshot,*,minimum=2):
    state=recovery_readiness(snapshot,minimum=minimum)
    return None if state=="not_enrolled" else max(0,minimum-snapshot["recovery_codes_remaining"])

def mfa_readiness_report(snapshot,*,minimum=2):
    status=recovery_readiness(snapshot,minimum=minimum)
    return {"enabled":snapshot["enabled"],"recovery_codes_remaining":snapshot["recovery_codes_remaining"],"recovery_status":status,"recovery_deficit":recovery_deficit(snapshot,minimum=minimum)}

def authorized_mfa_status(auth,uid,*,actor,authorize,minimum=2):
    validate_user_id(uid);validate_minimum(minimum)
    if actor is None or not callable(authorize) or authorize(actor,uid) is not True:raise PermissionError("MFA status denied")
    return mfa_readiness_report(mfa_snapshot(auth,uid),minimum=minimum)

def mfa_status_change(previous,current):
    a,b=map(mfa_readiness_report,(previous,current))
    return {"enrollment_changed":a["enabled"]!=b["enabled"],"recovery_count_delta":b["recovery_codes_remaining"]-a["recovery_codes_remaining"]}

def mfa_readiness_router(auth,*,minimum=2):
    validate_minimum(minimum)
    router=APIRouter(prefix="/auth/mfa",tags=["auth"])
    @router.get("/readiness")
    def readiness(response:Response,user=Depends(auth.current_user)):
        response.headers["Cache-Control"]="no-store"
        return mfa_readiness_report(mfa_snapshot(auth,user["id"]),minimum=minimum)
    return router
