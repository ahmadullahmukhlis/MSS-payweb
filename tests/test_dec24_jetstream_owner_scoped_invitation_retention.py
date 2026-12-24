import pytest
from fastapi import HTTPException
from pyweb import Database
from pyweb.auth import User
from pyweb.teams import Teams,Team,TeamInvite
from pyweb.jetstream_invite_retention import team_expired_invites

@pytest.fixture
def service():
    db=Database("sqlite://")
    for m in (User,Team,TeamInvite):m.__table__.create(db.engine)
    with db.transaction() as s:
        for i in (1,2):s.add(User(id=i,email=f"owner{i}@example.test",password_hash="x"))
        s.flush()
        for i in (1,2):s.add(Team(id=i,owner_id=i,name=f"Team{i}"))
        s.flush()
        for i,team,expiry,role in [(1,1,99,"member"),(2,1,98,"admin"),
                (3,1,101,"member"),(4,2,97,"member")]:
            s.add(TeamInvite(digest=f"{i:064x}",team_id=team,email=f"user{i}@example.test",expires=expiry,role=role))
    yield Teams(db)
    db.engine.dispose()

def test_owner_preview_and_cleanup(service):
    assert team_expired_invites(service,1,1,now=100,limit=1)=={
        "selected":1,"roles":{"member":0,"admin":1},"removed":0,"more":True,"cutoff":100}
    assert team_expired_invites(service,1,1,now=100,limit=1,confirmed=True)["removed"]==1
    assert team_expired_invites(service,1,1,now=100,confirmed=True)["removed"]==1
    with service.db.transaction() as s:
        assert s.get(TeamInvite,f"{3:064x}") is not None
        assert s.get(TeamInvite,f"{4:064x}") is not None

def test_other_owner_denied(service):
    for confirmed in (False,True):
        with pytest.raises(HTTPException) as exc:
            team_expired_invites(service,2,1,now=100,confirmed=confirmed)
        assert exc.value.status_code==403
    assert team_expired_invites(service,1,1,now=100)["selected"]==2
