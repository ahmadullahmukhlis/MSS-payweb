"""Active team selection with membership revalidation on every access."""
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import ForeignKey,delete
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model
from .teams import Team,TeamMember

class ActiveTeam(Model):
    __tablename__="pyweb_active_teams"
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),primary_key=True)
    team_id:Mapped[int]=mapped_column(ForeignKey("pyweb_teams.id",ondelete="CASCADE"),index=True)

class ActiveTeams:
    def __init__(self,db):self.db=db
    @staticmethod
    def _membership(session,uid,tid):
        team=session.get(Team,tid)
        if team is None:return None
        if team.owner_id==uid:return {"id":team.id,"name":team.name,"role":"owner"}
        member=session.get(TeamMember,(tid,uid))
        if member is None:return None
        return {"id":team.id,"name":team.name,"role":member.role}

    def select(self,uid,tid):
        if type(tid) is not int or tid<=0:raise ValueError("Invalid team ID")
        with self.db.transaction() as s:
            membership=self._membership(s,uid,tid)
            if membership is None:raise HTTPException(404,"Team unavailable")
            s.merge(ActiveTeam(user_id=uid,team_id=tid))
            return membership

    def current(self,uid):
        with self.db.transaction() as s:
            active=s.get(ActiveTeam,uid)
            return self._membership(s,uid,active.team_id) if active else None

    def clear(self,uid):
        with self.db.transaction() as s:
            s.execute(delete(ActiveTeam).where(ActiveTeam.user_id==uid))

    def require(self,current_user,*roles):
        accepted=frozenset(roles or ("owner","admin","member"))
        if not accepted<={"owner","admin","member"}:raise ValueError("Invalid team roles")
        def dependency(user=Depends(current_user)):
            team=self.current(user["id"])
            if team is None or team["role"] not in accepted:raise HTTPException(403,"Team access denied")
            return team
        return dependency

class Selection(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    team_id:int=Field(gt=0)

def active_team_router(auth):
    service=ActiveTeams(auth.db)
    router=APIRouter(prefix="/account/active-team")
    @router.get("")
    def current(response:Response,user=Depends(auth.current_user)):
        response.headers["Cache-Control"]="no-store"
        return {"team":service.current(user["id"])}
    @router.put("")
    def select(data:Selection,response:Response,user=Depends(auth.current_user)):
        response.headers["Cache-Control"]="no-store"
        return service.select(user["id"],data.team_id)
    @router.delete("",status_code=204)
    def clear(user=Depends(auth.current_user)):
        service.clear(user["id"])
        return Response(status_code=204,headers={"Cache-Control":"no-store"})
    return router
