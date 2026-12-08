from fastapi import APIRouter,Depends,Response
from .accounts import AccountState
from .recovery import RecoveryCodes

def status_router(auth):
    router=APIRouter(prefix="/auth/mfa",tags=["auth"])
    @router.get("/status")
    def status(response:Response,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            state=s.get(AccountState,user["id"])
            enabled=bool(state and state.mfa_secret)
            remaining=RecoveryCodes.count(s,user["id"]) if enabled else 0
        response.headers["Cache-Control"]="no-store"
        return {"enabled":enabled,"recovery_codes_remaining":remaining}
    return router
