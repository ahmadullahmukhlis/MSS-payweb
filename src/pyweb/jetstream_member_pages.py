"""Bounded member inventory with current team membership checks."""
from sqlalchemy import select
from .teams import Teams,TeamMember

def member_page(service,uid,team_id,*,after=0,limit=100):
    if not isinstance(service,Teams):raise TypeError("Teams required")
    if any(type(v) is not int or not 1<=v<2**63 for v in (uid,team_id)):
        raise ValueError("Invalid identity")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100:
        raise ValueError("Invalid pagination")
    with service.db.transaction() as s:
        team=service._team(s,team_id,uid)
        rows=s.execute(select(TeamMember.user_id,TeamMember.role).where(
            TeamMember.team_id==team_id,TeamMember.user_id>after,
            TeamMember.user_id!=team.owner_id).order_by(TeamMember.user_id).limit(limit+1)).all()
        owner=team.owner_id
    return {"owner_id":owner,"members":[{"user_id":i,"role":r} for i,r in rows[:limit]],
            "next_after":rows[limit-1][0] if len(rows)>limit else None}

def roster_role(role):
    if role not in ("owner","admin","member"): raise ValueError("Invalid role")
    return role

def roster_identity(value):
    if type(value) is not int or not 1<=value<2**63: raise ValueError("Invalid identity")
    return value

def roster_role_page(service,uid,team_id,*,role,after=0,limit=100):
    role=roster_role(role);roster_identity(uid);roster_identity(team_id)
    if not isinstance(service,Teams) or type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=100: raise ValueError("Invalid page")
    with service.db.transaction() as s:
        team=service._team(s,team_id,uid)
        if role=="owner": return {"members":[{"user_id":team.owner_id,"role":"owner"}] if team.owner_id>after else [],"next_after":None}
        rows=s.execute(select(TeamMember.user_id,TeamMember.role).where(TeamMember.team_id==team_id,TeamMember.role==role,TeamMember.user_id>after,TeamMember.user_id!=team.owner_id).order_by(TeamMember.user_id).limit(limit+1)).all()
    return {"members":[{"user_id":i,"role":r} for i,r in rows[:limit]],"next_after":rows[limit-1][0] if len(rows)>limit else None}

def roster_counts(service,uid,team_id):
    from sqlalchemy import func
    roster_identity(uid);roster_identity(team_id)
    if not isinstance(service,Teams): raise TypeError("Teams required")
    with service.db.transaction() as s:
        team=service._team(s,team_id,uid)
        rows=s.execute(select(TeamMember.role,func.count()).where(TeamMember.team_id==team_id,TeamMember.user_id!=team.owner_id).group_by(TeamMember.role)).all()
        result={"owner":1,"admin":0,"member":0}
        for role,count in rows:
            if role not in ("admin","member"): raise ValueError("Invalid stored role")
            result[role]=count
        return result

def roster_total(service,uid,team_id):
    return sum(roster_counts(service,uid,team_id).values())

def roster_member_role(service,uid,team_id,member):
    roster_identity(uid);roster_identity(team_id);roster_identity(member)
    if not isinstance(service,Teams): raise TypeError("Teams required")
    with service.db.transaction() as s:
        team=service._team(s,team_id,uid)
        if member==team.owner_id: return "owner"
        row=s.get(TeamMember,(team_id,member))
        return None if row is None else roster_role(row.role)

def roster_require_member(service,uid,team_id,member):
    role=roster_member_role(service,uid,team_id,member)
    if role is None: raise LookupError("Member unavailable")
    return {"user_id":member,"role":role}

def roster_selected_roles(service,uid,team_id,members):
    if not isinstance(members,(tuple,list)) or not 1<=len(members)<=100 or len(set(members))!=len(members): raise ValueError("Invalid member selection")
    roster_identity(uid);roster_identity(team_id)
    for v in members: roster_identity(v)
    with service.db.transaction() as s:
        team=service._team(s,team_id,uid)
        rows=dict(s.execute(select(TeamMember.user_id,TeamMember.role).where(TeamMember.team_id==team_id,TeamMember.user_id.in_(members))).all())
        if team.owner_id in members: rows[team.owner_id]="owner"
    return {i:roster_role(rows[i]) if i in rows else None for i in members}

def roster_report(service,uid,team_id):
    counts=roster_counts(service,uid,team_id)
    return {"team_id":team_id,"counts":counts,"total":sum(counts.values())}

def roster_require_roles(service,uid,team_id,minimums):
    if not isinstance(minimums,dict) or not minimums.keys()<={"owner","admin","member"} or any(type(v) is not int or v<0 for v in minimums.values()): raise ValueError("Invalid minimums")
    report=roster_report(service,uid,team_id)
    if any(report["counts"][k]<v for k,v in minimums.items()): raise ValueError("Roster requirement unmet")
    return report
