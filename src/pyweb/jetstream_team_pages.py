"""Bounded inventory of teams the authenticated user owns or belongs to."""
from sqlalchemy import select,or_
from .teams import Teams,Team,TeamMember
def team_page(service,uid,*,after=0,limit=50):
    if not isinstance(service,Teams):raise TypeError("Team service required")
    if type(uid) is not int or not 1<=uid<2**63 or type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid team page")
    member=select(TeamMember.role).where(TeamMember.team_id==Team.id,TeamMember.user_id==uid).correlate(Team).scalar_subquery()
    stmt=select(Team.id,Team.name,Team.owner_id,member.label("member_role")).where(
        Team.id>after,or_(Team.owner_id==uid,member.in_(("member","admin")))).order_by(Team.id).limit(limit+1)
    with service.db.transaction() as s:rows=s.execute(stmt).all()
    return {"teams":[{"id":i,"name":n,"owner_id":o,"role":"owner" if o==uid else r} for i,n,o,r in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}

from sqlalchemy import func,case

def team_identity(uid):
    if type(uid) is not int or not 1<=uid<2**63: raise ValueError("Invalid user identity")
    return uid

def team_role_selection(roles):
    if not isinstance(roles,(list,tuple)) or not 1<=len(roles)<=3 or any(v not in ("owner","admin","member") for v in roles) or len(set(roles))!=len(roles):
        raise ValueError("Invalid roles")
    return tuple(roles)

def team_access_query(service,uid,roles=("owner","admin","member")):
    if not isinstance(service,Teams): raise TypeError("Team service required")
    uid=team_identity(uid);roles=team_role_selection(roles)
    member=select(TeamMember.role).where(TeamMember.team_id==Team.id,TeamMember.user_id==uid).correlate(Team).scalar_subquery()
    role=case((Team.owner_id==uid,"owner"),else_=member)
    return select(Team.id,Team.name,Team.owner_id,role.label("role")).where(role.in_(roles))

def team_role_page(service,uid,*,roles=("owner","admin","member"),after=0,limit=50):
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid page")
    stmt=team_access_query(service,uid,roles).where(Team.id>after).order_by(Team.id).limit(limit+1)
    with service.db.transaction() as s: rows=s.execute(stmt).all()
    return {"teams":[{"id":i,"name":n,"owner_id":o,"role":r} for i,n,o,r in rows[:limit]],"next_after":rows[limit-1][0] if len(rows)>limit else None}

def team_role_counts(service,uid):
    sub=team_access_query(service,uid).subquery()
    with service.db.transaction() as s: rows=dict(s.execute(select(sub.c.role,func.count()).group_by(sub.c.role)).all())
    return {r:rows.get(r,0) for r in ("owner","admin","member")}

def team_access_role(service,uid,team_id):
    team_identity(team_id)
    stmt=team_access_query(service,uid).where(Team.id==team_id)
    with service.db.transaction() as s: row=s.execute(stmt).one_or_none()
    return None if row is None else row.role

def team_require_roles(service,uid,team_id,roles):
    roles=team_role_selection(roles)
    role=team_access_role(service,uid,team_id)
    if role not in roles: raise PermissionError("Team unavailable")
    return role

def team_selected_roles(service,uid,identities):
    if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100: raise ValueError("Invalid team selection")
    for i in identities: team_identity(i)
    if len(set(identities))!=len(identities): raise ValueError("Duplicate teams")
    stmt=team_access_query(service,uid).where(Team.id.in_(identities))
    with service.db.transaction() as s: rows={r.id:r.role for r in s.execute(stmt)}
    return {i:rows.get(i) for i in identities}

def team_role_pages(service,uid,*,roles=("owner","admin","member"),after=0,limit=50,max_pages=10):
    if type(max_pages) is not int or not 1<=max_pages<=100: raise ValueError("Invalid page budget")
    for _ in range(max_pages):
        page=team_role_page(service,uid,roles=roles,after=after,limit=limit)
        yield page
        cursor=page["next_after"]
        if cursor is None: return
        if cursor<=after: raise RuntimeError("Team cursor did not advance")
        after=cursor

def team_collect_roles(service,uid,*,maximum=1000,**options):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid inventory budget")
    rows=[];cursor=None
    for page in team_role_pages(service,uid,**options):
        rows.extend(page["teams"]);cursor=page["next_after"]
        if len(rows)>maximum: raise ValueError("Team inventory exceeds budget")
    return {"teams":rows,"next_after":cursor,"complete":cursor is None}
