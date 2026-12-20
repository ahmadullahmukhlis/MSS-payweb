from fastapi import APIRouter,Depends,Response
from .accounts import AccountState
from .social import SocialIdentity
from sqlalchemy import select

def security_summary_router(auth,*,include_provider_count=False):
    if type(include_provider_count) is not bool:raise ValueError("Invalid summary policy")
    router=APIRouter(prefix="/auth",tags=["auth"])
    @router.get("/security/summary")
    def summary(response:Response,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            state=s.get(AccountState,user["id"])
            providers=list(s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==user["id"]).distinct().order_by(SocialIdentity.provider)))
            result={"email_verified":bool(state and state.verified),"mfa_enabled":bool(state and state.mfa_secret),"social_providers":providers}
        if include_provider_count:result["social_provider_count"]=len(providers)
        response.headers["Cache-Control"]="no-store"
        response.headers["Pragma"]="no-cache"
        response.headers["Vary"]="Authorization"
        return result
    return router
