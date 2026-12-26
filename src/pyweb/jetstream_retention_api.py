"""Explicit owner-scoped invitation maintenance using current authentication."""
import time
from typing import Annotated
from fastapi import APIRouter,Depends,HTTPException,Path,Query
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select,delete,func
from .teams import Teams,TeamInvite
from .jetstream_invite_retention import team_expired_invites
from .fortify import AccountRoute

TeamID=Annotated[int,Path(gt=0,lt=2**63)]
class Prune(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
    limit:int=Field(default=100,ge=1,le=500)
    confirmed:bool

def retention_router(service,auth):
    if not isinstance(service,Teams) or service.db is not auth.db:raise TypeError("Matching team service required")
    current=getattr(auth,"current_user",None);recent=getattr(auth,"recent_user",None)
    if not callable(current) or not callable(recent):raise ValueError("Install Fortify first")
    router=APIRouter(prefix="/account/team-retention",route_class=AccountRoute)
    def uid(user):
        identity=user.get("id") if isinstance(user,dict) else None
        if type(identity) is not int or not 1<=identity<2**63:raise HTTPException(401,"Authentication required")
        return identity

    @router.get("/{tid}/expired")
    def preview(tid:TeamID,limit:int=Query(100,ge=1,le=500),user=Depends(current)):
        return team_expired_invites(service,uid(user),tid,limit=limit)

    @router.get("/{tid}/expired/counts")
    def counts(tid:TeamID,user=Depends(current)):
        with service.db.transaction() as s:
            service._team(s,tid,uid(user),owner=True)
            rows=dict(s.execute(select(TeamInvite.role,func.count()).where(TeamInvite.team_id==tid,TeamInvite.expires<=int(time.time())).group_by(TeamInvite.role)).all())
            if not set(rows)<={"member","admin"}:raise HTTPException(409,"Invalid stored invitation role")
            return {"total":sum(rows.values()),"roles":{role:rows.get(role,0) for role in ("member","admin")}}

    @router.post("/{tid}/expired/prune")
    def prune(tid:TeamID,data:Prune,user=Depends(recent)):
        if not data.confirmed:raise HTTPException(403,"Confirmation required")
        try:return team_expired_invites(service,uid(user),tid,limit=data.limit,confirmed=True)
        except RuntimeError:raise HTTPException(409,"Invitation selection changed") from None
    return router
