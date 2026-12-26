import time
from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User
from pyweb.teams import Team,TeamMember,TeamInvite
from pyweb.jetstream import ActiveTeam
from pyweb.jetstream_install import install_jetstream

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"retention.db"))
    for model in (User,Team,TeamMember,TeamInvite,ActiveTeam):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
        s.flush();s.add_all([Team(id=i,owner_id=i,name=f"Team {i}") for i in (1,2)]);s.flush()
        now=int(time.time())
        for i,tid,expiry,role in [(1,1,now-100,"admin"),(2,1,now-50,"member"),(3,1,now+600,"member"),(4,2,now-50,"member")]:
            s.add(TeamInvite(digest=f"{i:064x}",team_id=tid,email=f"private{i}@example.test",expires=expiry,role=role))
    def current(x_user:int=Header(1)):return {"id":x_user}
    def recent(x_user:int=Header(1),x_recent:str=Header("")):
        if x_recent!="yes":raise HTTPException(403,"Confirmation required")
        return {"id":x_user}
    yield db,SimpleNamespace(db=db,current_user=current,recent_user=recent)
    db.dispose()

def test_retention_opt_in_and_privacy(setup):
    db,auth=setup
    app=FastAPI();install_jetstream(app,auth)
    assert TestClient(app).get("/api/account/team-retention/1/expired").status_code==404
    app=FastAPI();assert install_jetstream(app,auth,retention=True)
    c=TestClient(app);p="/api/account/team-retention/1/expired"
    result=c.get(p+"?limit=1")
    assert result.status_code==200 and result.json()["selected"]==1 and result.json()["more"]
    assert "private" not in result.text and "no-store" in result.headers["cache-control"]
    assert c.get(p+"/counts").json()=={"total":2,"roles":{"member":1,"admin":1}}
    assert c.get(p,headers={"X-User":"2"}).status_code==403
    assert c.post(p+"/prune",json={"confirmed":True}).status_code==403
    assert c.post(p+"/prune",headers={"X-Recent":"yes"},json={"confirmed":False}).status_code==403
    assert c.post(p+"/prune",headers={"X-Recent":"yes"},json={"confirmed":True,"limit":501}).status_code==422
    assert c.post(p+"/prune",headers={"X-Recent":"yes","X-User":"2"},json={"confirmed":True}).status_code==403
    assert c.post(p+"/prune",headers={"X-Recent":"yes"},json={"confirmed":True,"limit":1}).json()["removed"]==1
    assert c.post(p+"/prune",headers={"X-Recent":"yes"},json={"confirmed":True}).json()["removed"]==1
    assert c.get(p+"/counts").json()["total"]==0
    with db.transaction() as s:
        assert s.get(TeamInvite,f"{3:064x}") is not None and s.get(TeamInvite,f"{4:064x}") is not None

def test_requires_fortify(setup):
    db,auth=setup
    del auth.recent_user
    app=FastAPI()
    with pytest.raises(ValueError):install_jetstream(app,auth,retention=True)
    assert TestClient(app).get("/api/teams").status_code==404
