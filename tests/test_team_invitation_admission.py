import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User
from pyweb.teams import Teams,Team,TeamMember,TeamInvite
from pyweb.team_routes import team_router

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"teams.db"))
    for model in (User,Team,TeamMember,TeamInvite):model.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([User(id=i,email=f"u{i}@example.test",password_hash="unused") for i in (1,2,3)])
    service=Teams(db);tid=service.create(1,"Example")["id"]
    yield db,service,tid
    db.dispose()

def test_invitation_membership_and_rotation(setup):
    db,service,tid=setup
    with pytest.raises(HTTPException) as exc:service.invite(tid,1,"u1@example.test",reject_members=True)
    assert exc.value.status_code==409
    old=service.invite(tid,1,"u2@example.test")
    token=service.invite(tid,1,"U2@example.test")
    with pytest.raises(HTTPException):service.accept(2,old)
    with pytest.raises(HTTPException):service.accept(3,token)
    with pytest.raises(HTTPException):service.accept(True,token)
    with pytest.raises(HTTPException):service.accept(2,"!"*43)
    assert service.accept(2,token)["id"]==tid
    with pytest.raises(HTTPException) as exc:service.invite(tid,1,"u2@example.test",reject_members=True)
    assert exc.value.status_code==409
    assert service.members(tid,1)==[{"user_id":1,"role":"owner"},{"user_id":2,"role":"member"}]

def test_private_errors_and_account_admission(setup):
    db,service,tid=setup
    class Limit:
        def __init__(self):self.keys=[]
        def allow(self,key):self.keys.append(key);return not key.startswith("team:recipient:")
        def retry_after(self,key):return 12
    limit=Limit()
    class Auth:
        def current_user(self,x_user:int=Header(1)):return {"id":x_user}
    auth=Auth();auth.db=db;auth.account_limiter=limit
    app=FastAPI();sent=[];app.include_router(team_router(auth,lambda *args:sent.append(args)))
    c=TestClient(app)
    response=c.post(f"/teams/{tid}/invitations",json={"email":"u3@example.test"})
    assert response.status_code==429 and response.headers["Retry-After"]=="12"
    assert "no-store" in response.headers["Cache-Control"]
    assert not sent and not service.invitations(tid,1)
    assert "u3@example.test" not in repr(limit.keys)
    invalid=c.post("/teams/accept",json={"token":"private-invalid-token"})
    assert invalid.status_code==422 and "private-invalid-token" not in invalid.text
    assert c.post(f"/teams/{tid}/transfer",json={"user_id":True}).status_code==422
