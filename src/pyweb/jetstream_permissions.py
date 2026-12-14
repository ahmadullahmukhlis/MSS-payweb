"""Explicit permissions bound to current team membership inside business transactions."""
import re
from sqlalchemy import update
from fastapi import HTTPException
from .teams import Team,TeamMember
from .jetstream import ActiveTeam
class TeamPermissions:
    def __init__(self,roles):
        if not isinstance(roles,dict) or set(roles)!={"owner","admin","member"}:raise ValueError("Define all three role policies")
        self.roles={}
        for role,permissions in roles.items():
            items=frozenset(permissions)
            if len(items)>100 or any(not isinstance(p,str) or not re.fullmatch(r"[a-z][a-z0-9:_-]{0,79}",p) for p in items):raise ValueError("Invalid permission")
            self.roles[role]=items
        self.catalog=frozenset().union(*self.roles.values())
    def require(self,session,uid,team_id,*permissions,active=False):
        if not session.in_transaction():raise RuntimeError("Business transaction required")
        if type(uid) is not int or uid<=0 or type(team_id) is not int or team_id<=0 or type(active) is not bool:raise ValueError("Invalid identity")
        wanted=frozenset(permissions)
        if not wanted or not wanted<=self.catalog:raise ValueError("Unknown permission")
        # Use the same team-row write lock as Teams membership mutations.
        if session.execute(update(Team).where(Team.id==team_id).values(name=Team.name)).rowcount!=1:raise HTTPException(404,"Team unavailable")
        session.expire_all()
        team=session.get(Team,team_id)
        if team is None:raise HTTPException(404,"Team unavailable")
        if active:
            selection=session.get(ActiveTeam,uid)
            if selection is None or selection.team_id!=team_id:raise HTTPException(403,"Active team required")
        if team.owner_id==uid:role="owner"
        else:
            member=session.get(TeamMember,(team_id,uid))
            role=member.role if member else None
        if role not in self.roles or not wanted<=self.roles[role]:raise HTTPException(403,"Team permission denied")
        return {"team_id":team_id,"role":role}
