"""Remove stale active-team selections without changing membership or valid selections."""
from sqlalchemy import select,delete,or_
from .jetstream import ActiveTeam
from .teams import Team,TeamMember

def stale_selection():
    owner=select(Team.id).where(Team.id==ActiveTeam.team_id,Team.owner_id==ActiveTeam.user_id).correlate(ActiveTeam).exists()
    member=select(TeamMember.team_id).where(TeamMember.team_id==ActiveTeam.team_id,TeamMember.user_id==ActiveTeam.user_id).correlate(ActiveTeam).exists()
    return ~(owner|member)

def prune_selections(db,*,limit=100):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid batch limit")
    with db.transaction() as s:
        ids=list(s.scalars(select(ActiveTeam.user_id).where(stale_selection()).order_by(ActiveTeam.user_id).limit(limit+1)))
        if not ids:return {"removed":0,"more":False}
        removed=s.execute(delete(ActiveTeam).where(ActiveTeam.user_id.in_(ids[:limit]),stale_selection())).rowcount
        return {"removed":removed,"more":len(ids)>limit}
