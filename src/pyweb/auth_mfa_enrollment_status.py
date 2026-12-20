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
