from fastapi import APIRouter,Depends,Response
from .accounts import AccountState
from .social import SocialIdentity
from sqlalchemy import select

def security_summary_router(auth):
    router=APIRouter(prefix="/auth",tags=["auth"])
    @router.get("/security/summary")
    def summary(response:Response,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            state=s.get(AccountState,user["id"])
            providers=list(s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==user["id"]).order_by(SocialIdentity.provider)))
        response.headers["Cache-Control"]="no-store"
        return {"email_verified":bool(state and state.verified),"mfa_enabled":bool(state and state.mfa_secret),"social_providers":providers}
    return router
