from sqlalchemy import select
from fastapi import APIRouter,Depends,Response
from .social import SocialIdentity

def identities_router(auth):
    router=APIRouter(prefix="/auth/social",tags=["auth"])
    @router.get("/identities")
    def identities(response:Response,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            rows=s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==user["id"]).order_by(SocialIdentity.provider)).all()
        response.headers["Cache-Control"]="no-store"
        return {"providers":list(rows)}
    return router
