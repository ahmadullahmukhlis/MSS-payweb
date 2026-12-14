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
