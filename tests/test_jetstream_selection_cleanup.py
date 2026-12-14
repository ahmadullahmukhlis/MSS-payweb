from sqlalchemy import select
from pyweb import Database
from pyweb.auth import User
from pyweb.teams import Team,TeamMember
from pyweb.jetstream import ActiveTeam
from pyweb.jetstream_selection_cleanup import prune_selections

def test_cleanup_preserves_owner_and_current_members():
    db=Database("sqlite://")
    for m in (User,Team,TeamMember,ActiveTeam):m.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([User(id=i,email=f"u{i}@example.test",password_hash="x") for i in range(1,5)]);s.flush()
            s.add(Team(id=1,owner_id=1,name="Demo"));s.flush()
            s.add(TeamMember(team_id=1,user_id=2,role="member"));s.flush()
            s.add_all([ActiveTeam(user_id=i,team_id=1) for i in range(1,5)])
        assert prune_selections(db,limit=1)=={"removed":1,"more":True}
        assert prune_selections(db,limit=1)=={"removed":1,"more":False}
        with db.transaction() as s:assert list(s.scalars(select(ActiveTeam.user_id).order_by(ActiveTeam.user_id)))==[1,2]
    finally:db.engine.dispose()
