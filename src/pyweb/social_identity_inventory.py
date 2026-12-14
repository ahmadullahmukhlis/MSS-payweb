"""Owner-bound social login provider inventory without exposing external subjects."""
from sqlalchemy import select
from fastapi import APIRouter,Depends,HTTPException,Response
from .social import SocialIdentity
def linked_providers(db,owner):
    if type(owner) is not int or not 1<=owner<2**63:raise ValueError("Invalid owner")
    with db.transaction() as s:
        rows=list(s.scalars(select(SocialIdentity.provider).where(SocialIdentity.user_id==owner).order_by(SocialIdentity.provider).limit(101)))
    if len(rows)>100:raise ValueError("Provider inventory exceeds limit")
    return {"providers":rows}
def identity_router(auth):
    router=APIRouter(prefix="/account/social")
    @router.get("/providers")
    def listing(response:Response,user=Depends(auth.current_user)):
        if not isinstance(user,dict) or type(user.get("id")) is not int:raise HTTPException(401,"Authentication required")
        response.headers["Cache-Control"]="private, no-store"
        return linked_providers(auth.db,user["id"])
    return router
