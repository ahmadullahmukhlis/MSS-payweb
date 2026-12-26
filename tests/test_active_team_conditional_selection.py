from types import SimpleNamespace
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User
from pyweb.teams import Team,TeamMember
from pyweb.jetstream import ActiveTeam,ActiveTeams,active_team_router

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"active.db"))
    for model in (User,Team,TeamMember,ActiveTeam):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
        s.flush();s.add_all([Team(id=i,owner_id=1,name=f"Team {i}") for i in (1,2)]);s.flush()
        s.add(TeamMember(team_id=1,user_id=2,role="member"))
    app=FastAPI();app.include_router(active_team_router(SimpleNamespace(db=db,current_user=lambda:{"id":2})))
    yield db,ActiveTeams(db),TestClient(app)
    db.dispose()

def test_conditional_selection_and_stale_state(setup):
    db,service,c=setup
    p="/account/active-team"
    assert c.get(p+"/status").json()=={"team":None,"selected_id":None,"stale":False}
    assert c.put(p+"/conditional",json={"team_id":1,"expected":None}).status_code==200
    assert c.put(p+"/conditional",json={"team_id":1,"expected":None}).status_code==409
    assert c.put(p+"/conditional",json={"team_id":2,"expected":1}).status_code==404
    assert c.get(p+"/status").json()["selected_id"]==1
    with db.transaction() as s:s.delete(s.get(TeamMember,(1,2)))
    assert c.get(p+"/status").json()=={"team":None,"selected_id":1,"stale":True}
    assert c.post(p+"/conditional-clear",json={"expected":None}).status_code==409
    assert c.post(p+"/conditional-clear",json={"expected":1}).json()=={"cleared":True}
    assert c.post(p+"/conditional-clear",json={"expected":None}).json()=={"cleared":False}
    assert c.put(p+"/conditional",json={"team_id":True,"expected":None}).status_code==422
    assert "no-store" in c.get(p+"/status").headers["cache-control"]
    with pytest.raises(ValueError):service.select(True,1)
