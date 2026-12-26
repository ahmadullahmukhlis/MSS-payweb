import time
import pytest
from fastapi import FastAPI, Header
from fastapi.testclient import TestClient
from pyweb.auth import User
from pyweb.database import Database
from pyweb.teams import Teams, Team, TeamMember, TeamInvite
from pyweb.jetstream_roster_api import roster_router

@pytest.fixture
def client():
    db = Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine, tables=[
        User.__table__, Team.__table__, TeamMember.__table__, TeamInvite.__table__
    ])
    with db.transaction() as session:
        session.add_all([User(id=i, email=f"u{i}@example.test", password_hash="unused") for i in range(1, 5)])
        session.flush()
        session.add_all([Team(id=1, owner_id=1, name="One"), Team(id=2, owner_id=2, name="Two"), Team(id=3, owner_id=3, name="Three")])
        session.flush()
        session.add_all([TeamMember(team_id=1, user_id=2, role="admin"), TeamMember(team_id=1, user_id=3, role="member"), TeamMember(team_id=2, user_id=1, role="member")])
        session.add_all([
            TeamInvite(digest="a"*64, team_id=1, email="pending@example.test", role="member", expires=int(time.time())+300),
            TeamInvite(digest="b"*64, team_id=1, email="expired@example.test", role="admin", expires=int(time.time())-1),
        ])
    app = FastAPI()
    def current_user(x_user: int = Header(1)):
        return {"id": x_user}
    app.include_router(roster_router(Teams(db), current_user))
    with TestClient(app) as test:
        yield test
    db.engine.dispose()

P = "/account/team-roster"

def test_team_page(client):
    first = client.get(P+"/teams?limit=1")
    assert first.status_code == 200
    assert first.headers["cache-control"] == "private, no-store"
    assert first.json()["next_after"] == 1
    assert [r["id"] for r in client.get(P+"/teams?after=1").json()["teams"]] == [2]
    assert [r["id"] for r in client.get(P+"/teams?roles=owner").json()["teams"]] == [1]

def test_team_counts(client):
    assert client.get(P+"/teams/counts").json() == {"owner":1,"admin":0,"member":1}

def test_team_role(client):
    assert client.get(P+"/teams/2/role").json() == {"team_id":2,"role":"member"}
    assert client.get(P+"/teams/3/role").status_code == 404

def test_team_roles(client):
    assert client.post(P+"/teams/roles",json={"ids":[1,2,3]}).json() == {"roles":{"1":"owner","2":"member","3":None}}
    assert client.post(P+"/teams/roles",json={"ids":[1,1]}).status_code == 422
    assert client.post(P+"/teams/roles",json={"ids":[True]}).status_code == 422

def test_member_role_page(client):
    assert client.get(P+"/1/members/by-role?role=admin").json()["members"] == [{"user_id":2,"role":"admin"}]
    assert client.get(P+"/1/members/by-role?role=owner").json()["members"] == [{"user_id":1,"role":"owner"}]

def test_member_report(client):
    assert client.get(P+"/1/members/report").json() == {"team_id":1,"counts":{"owner":1,"admin":1,"member":1},"total":3}
    assert client.get(P+"/1/members/report",headers={"X-User":"4"}).status_code == 403

def test_member_role(client):
    assert client.get(P+"/1/members/2/role").json() == {"user_id":2,"role":"admin"}
    assert client.get(P+"/1/members/4/role").status_code == 404

def test_member_roles(client):
    assert client.post(P+"/1/members/roles",json={"ids":[1,2,4]}).json() == {"roles":{"1":"owner","2":"admin","4":None}}
    assert client.post(P+"/1/members/roles",json={"ids":[1]},headers={"X-User":"4"}).status_code == 403

def test_invitation_counts(client):
    assert client.get(P+"/1/invitations/counts").json() == {"active":1,"expired":1}
    assert client.get(P+"/1/invitations/counts",headers={"X-User":"2"}).status_code == 403

def test_expiring_invites(client):
    result=client.get(P+"/1/invitations/expiring?within=600")
    assert result.status_code == 200
    assert [v["email"] for v in result.json()["invitations"]] == ["pending@example.test"]
    assert "digest" not in result.text
    assert client.get(P+"/1/invitations/expiring?within=600",headers={"X-User":"2"}).status_code == 403
    assert client.get(P+"/1/invitations/expiring?within=0").status_code == 422

def test_existing_roster_endpoints(client):
    assert client.get(P+"/1/members").json()["owner_id"] == 1
    assert len(client.get(P+"/1/invitations").json()["invitations"]) == 1
