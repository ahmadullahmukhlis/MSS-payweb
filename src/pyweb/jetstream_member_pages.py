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
