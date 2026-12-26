import logging
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field,ConfigDict
from typing import Literal
from .teams import Teams

class Payload(BaseModel):
    model_config=ConfigDict(extra="forbid")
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
    user_id:int=Field(gt=0)

def team_router(auth,deliver):
    teams=Teams(auth.db)
    router=APIRouter(prefix="/teams",tags=["teams"])
    current=auth.current_user
    @router.post("",status_code=201)
    def create(data:Name,user=Depends(current)):return teams.create(user["id"],data.name)
    @router.get("")
    def listing(user=Depends(current)):return teams.list(user["id"])
    @router.post("/accept")
    def accept(data:Accept,user=Depends(current)):return teams.accept(user["id"],data.token)
    @router.get("/{tid}")
    def details(tid:int,user=Depends(current)):return teams.get(tid,user["id"])
    @router.patch("/{tid}")
    def rename(tid:int,data:Name,user=Depends(current)):return teams.rename(tid,user["id"],data.name)
    @router.get("/{tid}/members")
    def members(tid:int,user=Depends(current)):return teams.members(tid,user["id"])
    @router.post("/{tid}/invitations",status_code=202)
    def invite(tid:int,data:Invite,user=Depends(current)):
        if not callable(deliver):
            raise HTTPException(503,"Invitation delivery is not configured")
        token=teams.invite(tid,user["id"],data.email,data.role)
        try:
            deliver(data.email.casefold(),token)
        except Exception:
            # Delivery errors can contain credentials, recipients or token links.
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
