from sqlalchemy import select
from fastapi import APIRouter,Depends,Response
from .social import SocialIdentity

def identities_router(auth,*,include_count=False):
    if type(include_count) is not bool:raise ValueError("Invalid identity inventory policy")
    router=APIRouter(prefix="/auth/social",tags=["auth"])
    @router.get("/identities")
    def identities(response:Response,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            providers=list(s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==user["id"]).distinct().order_by(SocialIdentity.provider)))
        result={"providers":providers}
        if include_count:result["count"]=len(providers)
        response.headers["Cache-Control"]="no-store"
        response.headers["Pragma"]="no-cache"
        response.headers["Vary"]="Authorization"
        return result
    return router
