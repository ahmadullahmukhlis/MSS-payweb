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
        response.headers["Vary"]="Authorization, Cookie"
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

def mfa_action_name(action):
    if not isinstance(action,str) or not 1<=len(action)<=100 or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._:-" for c in action):raise ValueError("Invalid action")
    return action

def mfa_freshness_policy(seconds):
    if type(seconds) is not int or not 1<=seconds<=900:raise ValueError("Invalid freshness policy")
    return seconds

def mfa_proof_fresh(verified_at,now,*,maximum_age=120):
    mfa_freshness_policy(maximum_age)
    return type(verified_at) is int and type(now) is int and 0<=verified_at<=now and now-verified_at<=maximum_age

def mfa_action_policy(actions):
    if not isinstance(actions,dict) or not 1<=len(actions)<=100:raise ValueError("Invalid actions")
    return {mfa_action_name(k):mfa_freshness_policy(v) for k,v in actions.items()}

def mfa_action_age(actions,action):
    policy=mfa_action_policy(actions)
    if action not in policy:raise PermissionError("Action unavailable")
    return policy[action]

def mfa_require_enrolled(snapshot):
    if recovery_readiness(snapshot)=="not_enrolled":raise PermissionError("MFA required")
    return snapshot

def mfa_require_fresh(auth,uid,action,*,actions,verify,now):
    validate_user_id(uid);age=mfa_action_age(actions,action)
    if not callable(verify):raise TypeError("Trusted verification callback required")
    mfa_require_enrolled(mfa_snapshot(auth,uid))
    # Callback must verify server-side proof bound to the current session and action.
    if not mfa_proof_fresh(verify(uid,action),now,maximum_age=age):raise PermissionError("Fresh MFA proof required")
    return uid

def mfa_action_dependency(auth,action,*,actions,verify,clock):
    from fastapi import HTTPException
    mfa_action_age(actions,action)
    if not callable(clock) or not callable(verify):raise TypeError("Trusted callbacks required")
    def dependency(user=Depends(auth.current_user)):
        try:mfa_require_fresh(auth,user["id"],action,actions=actions,verify=verify,now=clock())
        except (PermissionError,ValueError,KeyError,TypeError):raise HTTPException(403,"Fresh MFA required",headers={"Cache-Control":"no-store","Vary":"Authorization, Cookie"}) from None
        return user
    return dependency

def mfa_action_execute(auth,uid,action,handler,*,actions,verify,now):
    if not callable(handler):raise TypeError("Handler required")
    return handler(mfa_require_fresh(auth,uid,action,actions=actions,verify=verify,now=now))

def mfa_action_report(actions):
    return tuple({"action":k,"maximum_age":v} for k,v in sorted(mfa_action_policy(actions).items()))
