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

def team_permission_policy(policy):
    if not isinstance(policy,TeamPermissions):raise TypeError('Expected team policy')
    return {role:tuple(sorted(values)) for role,values in policy.roles.items()}

def team_permission_selection(policy,permissions):
    team_permission_policy(policy)
    if not isinstance(permissions,(tuple,list)) or not 1<=len(permissions)<=100 or any(not isinstance(v,str) or v not in policy.catalog for v in permissions) or len(set(permissions))!=len(permissions):raise ValueError('Invalid permissions')
    return tuple(permissions)

def team_roles_for(policy,permissions):
    wanted=set(team_permission_selection(policy,permissions))
    return tuple(role for role in ('owner','admin','member') if wanted<=policy.roles[role])

def team_role_missing(policy,role,permissions):
    wanted=set(team_permission_selection(policy,permissions))
    if role not in policy.roles:raise ValueError('Unknown role')
    return tuple(sorted(wanted-policy.roles[role]))

def team_policy_restrict(policy,permissions):
    allowed=set(team_permission_selection(policy,permissions))
    return TeamPermissions({k:v&allowed for k,v in policy.roles.items()})

def team_policy_intersect(left,right):
    a,b=map(team_permission_policy,(left,right))
    return TeamPermissions({role:set(a[role])&set(b[role]) for role in a})

def team_policy_changes(before,after):
    a,b=map(team_permission_policy,(before,after))
    return {role:{'added':tuple(sorted(set(b[role])-set(a[role]))),'removed':tuple(sorted(set(a[role])-set(b[role])))} for role in a}

def team_require_policy(policy,session,uid,team_id,permissions,*,active=False):
    wanted=team_permission_selection(policy,permissions)
    return policy.require(session,uid,team_id,*wanted,active=active)

def team_authorized_operation(policy,session,uid,team_id,permissions,operation,*,active=False):
    from .orm_tools import sync_call
    if not callable(operation):raise TypeError('Operation required')
    context=team_require_policy(policy,session,uid,team_id,permissions,active=active)
    return sync_call(operation,session,context)

def team_permission_transaction(policy,db,uid,team_id,permissions,operation,*,active=False):
    if not callable(operation):raise TypeError('Operation required')
    team_permission_selection(policy,permissions)
    with db.transaction() as session:
        return team_authorized_operation(policy,session,uid,team_id,permissions,operation,active=active)
