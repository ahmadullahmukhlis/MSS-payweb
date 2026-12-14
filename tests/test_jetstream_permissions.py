import pytest
from fastapi import HTTPException
from pyweb import Database
from pyweb.auth import User
from pyweb.teams import Team,TeamMember,Teams
from pyweb.jetstream import ActiveTeam,ActiveTeams
from pyweb.jetstream_permissions import TeamPermissions
def test_team_membership_and_active_selection():
    db=Database("sqlite://")
    for m in (User,Team,TeamMember,ActiveTeam):m.__table__.create(db.engine)
    policy=TeamPermissions({"owner":["read","write"],"admin":["read","write"],"member":["read"]})
    try:
        with db.transaction() as s:
            s.add_all([User(id=1,email="a@example.test",password_hash="x"),User(id=2,email="b@example.test",password_hash="x")]);s.flush()
            s.add(Team(id=1,owner_id=1,name="Demo"));s.flush()
            s.add(TeamMember(team_id=1,user_id=2,role="member"))
        ActiveTeams(db).select(2,1)
        with db.transaction() as s:assert policy.require(s,2,1,"read",active=True)["role"]=="member"
        with pytest.raises(HTTPException):
            with db.transaction() as s:policy.require(s,2,1,"write")
        Teams(db).change_role(1,1,2,"admin")
        with db.transaction() as s:assert policy.require(s,2,1,"write")["role"]=="admin"
        Teams(db).remove(1,1,2)
        with pytest.raises(HTTPException):
            with db.transaction() as s:policy.require(s,2,1,"read",active=True)
    finally:db.engine.dispose()
