import time
from fastapi import APIRouter,Depends,HTTPException,Response
from fastapi.security import HTTPAuthorizationCredentials
from .auth import Token
def lifetime_router(auth):
    router=APIRouter(prefix="/auth",tags=["auth"])
    @router.get("/token/lifetime")
    def lifetime(response:Response,credentials:HTTPAuthorizationCredentials=Depends(auth.bearer),user=Depends(auth.current_user)):
        now=int(time.time())
        with auth.db.transaction() as s:
            row=s.get(Token,auth.digest(credentials.credentials))
            if row is None or row.user_id!=user["id"] or row.expires<=now:raise HTTPException(401,"Invalid token")
            expiry=row.expires
        response.headers["Cache-Control"]="no-store"
        return {"expires_at":expiry,"expires_in":expiry-now}
    return router
