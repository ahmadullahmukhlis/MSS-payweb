"""Active team selection with membership revalidation on every access."""
from fastapi import APIRouter,Depends,HTTPException,Response
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import ForeignKey,delete,update
from .auth import User
from .fortify import AccountRoute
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
        if member is None or member.role not in ("admin","member"):return None
        return {"id":team.id,"name":team.name,"role":member.role}

    @staticmethod
    def _identity(value):
        if type(value) is not int or not 1<=value<2**63:raise ValueError("Invalid identity")
        return value

    def _lock(self,s,uid):
        if s.execute(update(User).where(User.id==uid).values(email=User.email)).rowcount!=1:
            raise HTTPException(401,"Unknown account")

    def _select(self,s,uid,tid):
        if s.execute(update(Team).where(Team.id==tid).values(name=Team.name)).rowcount!=1:
            raise HTTPException(404,"Team unavailable")
        membership=self._membership(s,uid,tid)
        if membership is None:raise HTTPException(404,"Team unavailable")
        s.merge(ActiveTeam(user_id=uid,team_id=tid))
        return membership

    def select(self,uid,tid):
        self._identity(uid);self._identity(tid)
        with self.db.transaction() as s:
            self._lock(s,uid)
            return self._select(s,uid,tid)

    def selection_status(self,uid):
        self._identity(uid)
        with self.db.transaction() as s:
            row=s.get(ActiveTeam,uid)
            team=self._membership(s,uid,row.team_id) if row else None
            return {"team":team,"selected_id":row.team_id if row else None,"stale":row is not None and team is None}

    def current(self,uid):
        return self.selection_status(uid)["team"]

    def compare_and_select(self,uid,tid,*,expected):
        self._identity(uid);self._identity(tid)
        if expected is not None:self._identity(expected)
        with self.db.transaction() as s:
            self._lock(s,uid)
            row=s.get(ActiveTeam,uid)
            if (row.team_id if row else None)!=expected:raise HTTPException(409,"Active team selection changed")
            return self._select(s,uid,tid)

    def compare_and_clear(self,uid,*,expected):
        self._identity(uid)
        if expected is not None:self._identity(expected)
        with self.db.transaction() as s:
            self._lock(s,uid)
            row=s.get(ActiveTeam,uid)
            if (row.team_id if row else None)!=expected:raise HTTPException(409,"Active team selection changed")
            if row:s.delete(row)
            return row is not None

    def clear(self,uid):
        self._identity(uid)
        with self.db.transaction() as s:
            self._lock(s,uid)
            s.execute(delete(ActiveTeam).where(ActiveTeam.user_id==uid))

    def clear_stale(self,uid):
        self._identity(uid)
        with self.db.transaction() as s:
            self._lock(s,uid)
            row=s.get(ActiveTeam,uid)
            if row is None or self._membership(s,uid,row.team_id) is not None:return False
            s.delete(row);return True

    def require(self,current_user,*roles):
        if not callable(current_user):raise TypeError('Authentication dependency required')
        if any(not isinstance(role,str) for role in roles):raise ValueError('Invalid team roles')
        accepted=frozenset(roles or ("owner","admin","member"))
        if not accepted<={"owner","admin","member"}:raise ValueError("Invalid team roles")
        def dependency(user=Depends(current_user)):
            if not isinstance(user,dict) or type(user.get('id')) is not int or not 1<=user['id']<2**63:raise HTTPException(401,'Authentication required')
            team=self.current(user["id"])
            if team is None or team["role"] not in accepted:raise HTTPException(403,"Team access denied")
            return team
        return dependency

class Selection(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    team_id:int=Field(gt=0,lt=2**63)

class ConditionalSelection(Selection):
    expected:int|None=Field(gt=0,lt=2**63)

class ConditionalClear(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    expected:int|None=Field(gt=0,lt=2**63)

def active_team_router(auth):
    service=ActiveTeams(auth.db)
    router=APIRouter(prefix="/account/active-team",route_class=AccountRoute)
    @router.post('/clear-stale')
    def clear_stale(response:Response,user=Depends(auth.current_user)):
        response.headers['Cache-Control']='no-store'
        return {'cleared':service.clear_stale(user['id'])}
    @router.get("/status")
    def status(response:Response,user=Depends(auth.current_user)):
        response.headers["Cache-Control"]="no-store"
        return service.selection_status(user["id"])
    @router.put("/conditional")
    def switch(data:ConditionalSelection,response:Response,user=Depends(auth.current_user)):
        response.headers['Cache-Control']='no-store'
        return service.compare_and_select(user["id"],data.team_id,expected=data.expected)
    @router.post("/conditional-clear")
    def clear_conditional(data:ConditionalClear,response:Response,user=Depends(auth.current_user)):
        response.headers['Cache-Control']='no-store'
        return {"cleared":service.compare_and_clear(user["id"],expected=data.expected)}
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
