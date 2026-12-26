"""Team-scoped access control with owner-only administrative mutations."""
import secrets,time,re
from sqlalchemy import String,Integer,ForeignKey,select,delete,update
from sqlalchemy.orm import Mapped,mapped_column
from fastapi import HTTPException
from .database import Model
from .auth import User
from .security import digest

class Team(Model):
    __tablename__="pyweb_teams"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner_id:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    name:Mapped[str]=mapped_column(String(120))

class TeamMember(Model):
    __tablename__="pyweb_team_members"
    team_id:Mapped[int]=mapped_column(ForeignKey("pyweb_teams.id",ondelete="CASCADE"),primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),primary_key=True)
    role:Mapped[str]=mapped_column(String(20))

class TeamInvite(Model):
    __tablename__="pyweb_team_invites"
    digest:Mapped[str]=mapped_column(String(64),primary_key=True)
    team_id:Mapped[int]=mapped_column(ForeignKey("pyweb_teams.id",ondelete="CASCADE"),index=True)
    email:Mapped[str]=mapped_column(String(254))
    role:Mapped[str]=mapped_column(String(20))
    expires:Mapped[int]=mapped_column(Integer)

class Teams:
    def __init__(self,db):self.db=db
    def _name(self,name):
        if not isinstance(name,str) or not 1<=len(name.strip())<=120:raise ValueError("Invalid team name")
        return name.strip()
    def _role(self,role):
        if role not in ("member","admin"):raise ValueError("Invalid member role")
        return role
    def _team(self,s,tid,uid,owner=False,write=False):
        if write:
            # A no-op UPDATE serializes mutations on the team row, including SQLite.
            s.execute(update(Team).where(Team.id==tid).values(name=Team.name))
        t=s.get(Team,tid)
        if not t:raise HTTPException(404,"Team not found")
        if t.owner_id==uid:return t
        if owner or not s.get(TeamMember,(tid,uid)):raise HTTPException(403,"Forbidden team access")
        return t
    def _public(self,t):return {"id":t.id,"name":t.name,"owner_id":t.owner_id}
    def create(self,uid,name):
        with self.db.transaction() as s:
            t=Team(owner_id=uid,name=self._name(name));s.add(t);s.flush();return self._public(t)
    def list(self,uid):
        with self.db.transaction() as s:
            rows=s.scalars(select(Team).where((Team.owner_id==uid)|Team.id.in_(select(TeamMember.team_id).where(TeamMember.user_id==uid))).order_by(Team.id))
            return [self._public(t) for t in rows]
    def get(self,tid,uid):
        with self.db.transaction() as s:return self._public(self._team(s,tid,uid))
    def rename(self,tid,uid,name):
        with self.db.transaction() as s:
            t=self._team(s,tid,uid,owner=True,write=True);t.name=self._name(name);return self._public(t)
    def members(self,tid,uid):
        with self.db.transaction() as s:
            t=self._team(s,tid,uid)
            return [{"user_id":t.owner_id,"role":"owner"}]+[{"user_id":m.user_id,"role":m.role} for m in s.scalars(select(TeamMember).where(TeamMember.team_id==tid).order_by(TeamMember.user_id))]
    def invite(self,tid,uid,email,role="member",ttl=86400,*,reject_members=False):
        if type(reject_members) is not bool:raise ValueError('Invalid invitation policy')
        if not isinstance(email,str):raise ValueError("Invalid email")
        import re
        email=email.strip().casefold()
        if not 3<=len(email)<=254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email) or any(ord(c)<32 or ord(c)==127 for c in email):raise ValueError("Invalid email")
        if type(ttl) is not int or not 60<=ttl<=604800:raise ValueError("Invalid invitation lifetime")
        role=self._role(role);raw=secrets.token_urlsafe(32)
        with self.db.transaction() as s:
            team=self._team(s,tid,uid,owner=True,write=True)
            if reject_members:
                target=s.scalar(select(User.id).where(User.email==email))
                if target is not None and (target==team.owner_id or s.get(TeamMember,(tid,target)) is not None):
                    raise HTTPException(409,"Account already belongs to team")
            s.execute(delete(TeamInvite).where(TeamInvite.team_id==tid,TeamInvite.email==email))
            s.add(TeamInvite(digest=digest(raw),team_id=tid,email=email,role=role,expires=int(time.time())+ttl))
        return raw
    def accept(self,uid,raw):
        if type(uid) is not int or not 1<=uid<2**63 or not isinstance(raw,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):raise HTTPException(400,"Invalid invitation")
        with self.db.transaction() as s:
            if s.execute(update(User).where(User.id==uid).values(email=User.email)).rowcount!=1:
                raise HTTPException(400,"Invalid invitation")
            invite=s.get(TeamInvite,digest(raw));user=s.get(User,uid)
            if not invite or not user or invite.expires<=time.time() or invite.email!=user.email.casefold():raise HTTPException(400,"Invalid invitation")
            tid=invite.team_id
            s.execute(update(Team).where(Team.id==tid).values(name=Team.name))
            s.expire_all()
            invite=s.get(TeamInvite,digest(raw))
            t=s.get(Team,tid)
            if not t or not invite or invite.team_id!=tid or invite.email!=user.email.casefold() or invite.expires<=time.time() or invite.role not in ('member','admin'):raise HTTPException(400,"Invalid invitation")
            if s.execute(delete(TeamInvite).where(TeamInvite.digest==digest(raw),TeamInvite.expires>int(time.time()))).rowcount!=1:raise HTTPException(400,"Invalid invitation")
            if uid!=t.owner_id and not s.get(TeamMember,(tid,uid)):s.add(TeamMember(team_id=tid,user_id=uid,role=invite.role))
            return self._public(t)
    def invitations(self,tid,uid,*,limit=50):
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid invitation limit")
        with self.db.transaction() as s:
            self._team(s,tid,uid,owner=True)
            rows=s.scalars(select(TeamInvite).where(TeamInvite.team_id==tid,TeamInvite.expires>int(time.time())).order_by(TeamInvite.expires,TeamInvite.email).limit(limit))
            return [{"email":row.email,"role":row.role,"expires":row.expires} for row in rows]
    def revoke_token(self,tid,raw):
        """Internal compensation for a failed delivery; does not revoke a newer invite."""
        with self.db.transaction() as s:
            return bool(s.execute(delete(TeamInvite).where(TeamInvite.team_id==tid,TeamInvite.digest==digest(raw))).rowcount)
    def prune_invitations(self):
        with self.db.transaction() as s:
            return s.execute(delete(TeamInvite).where(TeamInvite.expires<=int(time.time()))).rowcount
    def revoke_invitation(self,tid,uid,email):
        with self.db.transaction() as s:
            self._team(s,tid,uid,owner=True,write=True)
            return bool(s.execute(delete(TeamInvite).where(TeamInvite.team_id==tid,TeamInvite.email==email.strip().casefold())).rowcount)
    def change_role(self,tid,uid,member,role):
        role=self._role(role)
        with self.db.transaction() as s:
            self._team(s,tid,uid,owner=True,write=True)
            m=s.get(TeamMember,(tid,member))
            if not m:raise HTTPException(404,"Member not found")
            m.role=role
    def remove(self,tid,uid,member):
        with self.db.transaction() as s:
            self._team(s,tid,uid,owner=True,write=True)
            return bool(s.execute(delete(TeamMember).where(TeamMember.team_id==tid,TeamMember.user_id==member)).rowcount)
    def leave(self,tid,uid):
        with self.db.transaction() as s:
            t=self._team(s,tid,uid,write=True)
            if t.owner_id==uid:raise HTTPException(409,"Transfer ownership before leaving")
            s.execute(delete(TeamMember).where(TeamMember.team_id==tid,TeamMember.user_id==uid))
    def transfer(self,tid,uid,new_owner):
        with self.db.transaction() as s:
            t=self._team(s,tid,uid,owner=True,write=True)
            m=s.get(TeamMember,(tid,new_owner))
            if not m:raise HTTPException(404,"Member not found")
            s.delete(m);s.add(TeamMember(team_id=tid,user_id=uid,role="admin"));t.owner_id=new_owner
    def delete(self,tid,uid):
        with self.db.transaction() as s:s.delete(self._team(s,tid,uid,owner=True,write=True))
