from fastapi import APIRouter,Depends,HTTPException,Request,Response,Query
from pydantic import BaseModel,Field,ConfigDict
from typing import Literal
from .teams import Teams
from .services import RateLimiter
from .fortify import AccountRoute
from .orm_tools import sync_call
import hashlib
import logging

class Payload(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
class Name(Payload):
    name:str=Field(min_length=1,max_length=120,pattern=r"\S")
class Invite(Payload):
    email:str=Field(min_length=3,max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    role:Literal["member","admin"]="member"
class Accept(Payload):
    token:str=Field(min_length=43,max_length=43,pattern=r"^[A-Za-z0-9_-]+$")
class Role(Payload):
    role:Literal["member","admin"]
class Transfer(Payload):
    user_id:int=Field(gt=0,lt=2**63)

def team_router(auth,deliver=None,*,limiter=None):
    teams=Teams(auth.db)
    router=APIRouter(prefix="/teams",tags=["teams"],route_class=AccountRoute)
    current=auth.current_user
    limiter=RateLimiter(10,60) if limiter is None else limiter
    def admit(backend,key):
        if backend.allow(key) is True:return
        retry=getattr(backend,"retry_after",None)
        delay=retry(key) if callable(retry) else None
        raise HTTPException(429,'Too many attempts',headers={"Retry-After":str(delay)} if type(delay) is int and delay>0 else None)
    def limited(request:Request):
        admit(limiter,'team-invite:'+ (request.client.host if request.client else 'unknown'))
    def account_limit(uid,action):
        if type(uid) is not int or not 1<=uid<2**63:raise HTTPException(401,"Authentication required")
        admit(getattr(auth,"account_limiter",limiter),"team:"+action+":"+str(uid))
    @router.get('/capabilities')
    def capabilities(response:Response,user=Depends(current)):
        response.headers['Cache-Control']='no-store'
        return {'enabled':True,'invitations':callable(deliver)}
    @router.post("",status_code=201)
    def create(data:Name,user=Depends(current)):return teams.create(user["id"],data.name)
    @router.get("")
    def listing(user=Depends(current)):return teams.list(user["id"])
    @router.post("/accept",dependencies=[Depends(limited)])
    def accept(data:Accept,user=Depends(current)):
        account_limit(user["id"],"accept")
        return teams.accept(user["id"],data.token)
    @router.get("/{tid}")
    def details(tid:int,user=Depends(current)):return teams.get(tid,user["id"])
    @router.patch("/{tid}")
    def rename(tid:int,data:Name,user=Depends(current)):return teams.rename(tid,user["id"],data.name)
    @router.get("/{tid}/members")
    def members(tid:int,user=Depends(current)):return teams.members(tid,user["id"])
    @router.get("/{tid}/invitations")
    def invitations(tid:int,response:Response,limit:int=Query(50,ge=1,le=100),user=Depends(current)):
        response.headers["Cache-Control"]="no-store"
        return teams.invitations(tid,user["id"],limit=limit)
    @router.post("/{tid}/invitations",status_code=202,dependencies=[Depends(limited)])
    def invite(tid:int,data:Invite,user=Depends(current)):
        if not callable(deliver):raise HTTPException(503,"Invitation mail is not configured")
        account_limit(user["id"],"invite")
        email=data.email.casefold()
        admit(getattr(auth,"account_limiter",limiter),"team:recipient:"+hashlib.sha256(email.encode()).hexdigest())
        token=teams.invite(tid,user["id"],email,data.role,reject_members=True)
        try:sync_call(deliver,email,token)
        except Exception:
            teams.revoke_token(tid,token)
            logging.getLogger(__name__).warning("Team invitation delivery failed")
            raise HTTPException(503,"Invitation delivery failed") from None
        return {"sent":True}
    @router.delete("/{tid}/invitations")
    def revoke(tid:int,data:Invite,user=Depends(current)):return {"revoked":teams.revoke_invitation(tid,user["id"],data.email)}
    @router.patch("/{tid}/members/{member}")
    def change_role(tid:int,member:int,data:Role,user=Depends(current)):
        teams.change_role(tid,user["id"],member,data.role);return {"updated":True}
    @router.delete("/{tid}/members/{member}")
    def remove(tid:int,member:int,user=Depends(current)):return {"removed":teams.remove(tid,user["id"],member)}
    @router.post("/{tid}/leave")
    def leave(tid:int,user=Depends(current)):
        teams.leave(tid,user["id"]);return {"left":True}
    @router.post("/{tid}/transfer")
    def transfer(tid:int,data:Transfer,user=Depends(current)):
        teams.transfer(tid,user["id"],data.user_id);return {"transferred":True}
    @router.delete("/{tid}")
    def delete(tid:int,user=Depends(current)):
        teams.delete(tid,user["id"]);return {"deleted":True}
    return router
