import pytest
from fastapi import HTTPException
from pyweb import Database
from pyweb.auth import User
from pyweb.teams import Team,TeamMember
from pyweb.jetstream import ActiveTeam,ActiveTeams

def test_membership_rechecked_after_removal():
    db=Database("sqlite://")
    for model in (User,Team,TeamMember,ActiveTeam):model.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([User(id=1,email="a@example.org",password_hash="x"),User(id=2,email="b@example.org",password_hash="x")])
            s.flush()
            s.add(Team(id=10,owner_id=1,name="Demo"));s.flush()
            s.add(TeamMember(team_id=10,user_id=2,role="member"))
        teams=ActiveTeams(db)
        assert teams.select(1,10)["role"]=="owner"
        assert teams.select(2,10)["role"]=="member"
        with db.transaction() as s:s.delete(s.get(TeamMember,(10,2)))
        assert teams.current(2) is None
        with pytest.raises(HTTPException):teams.select(2,10)
        teams.clear(1);assert teams.current(1) is None
    finally:db.engine.dispose()
