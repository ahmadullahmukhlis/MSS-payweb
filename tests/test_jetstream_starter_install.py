from types import SimpleNamespace
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
import pytest
from pyweb.auth import User
from pyweb.database import Database
from pyweb.teams import Team, TeamMember, TeamInvite
from pyweb.jetstream import ActiveTeam
from pyweb.jetstream_install import install_jetstream, install_jetstream_from_env
from pyweb.password_recovery import smtp_delivery_from_env

@pytest.fixture
def auth():
    db=Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,Team.__table__,TeamMember.__table__,TeamInvite.__table__,ActiveTeam.__table__])
    with db.transaction() as session:
        session.add_all([User(id=1,email="owner@example.test",password_hash="unused"),User(id=2,email="member@example.test",password_hash="unused")])
    def current_user():
        return {"id":1,"email":"owner@example.test"}
    yield SimpleNamespace(db=db,current_user=current_user)
    db.dispose()

def test_disabled_by_default(auth,monkeypatch):
    monkeypatch.delenv("PYWEB_JETSTREAM_TEAMS",raising=False)
    app=FastAPI()
    assert install_jetstream_from_env(app,auth) is False
    assert TestClient(app).get("/api/teams").status_code==404

def test_invalid_setting(auth,monkeypatch):
    monkeypatch.setenv("PYWEB_JETSTREAM_TEAMS","typo")
    with pytest.raises(ValueError):
        install_jetstream_from_env(FastAPI(),auth)

def test_install_workflow(auth):
    app=FastAPI()
    sent=[]
    assert install_jetstream(app,auth,deliver=lambda email,token:sent.append((email,token)))
    assert install_jetstream(app,auth) is False
    client=TestClient(app)
    result=client.post("/api/teams",json={"name":"Platform"})
    assert result.status_code==201
    tid=result.json()["id"]
    assert client.get("/api/teams").json()[0]["id"]==tid
    assert client.put("/api/account/active-team",json={"team_id":tid}).status_code==200
    assert client.get("/api/account/active-team").json()["team"]["id"]==tid
    assert client.get("/api/account/team-roster/teams/counts").json()["owner"]==1
    assert client.post(f"/api/teams/{tid}/invitations",json={"email":"MEMBER@example.test"}).status_code==202
    assert sent[0][0]=="member@example.test" and len(sent[0][1])==43
    assert client.delete("/api/account/active-team").status_code==204

def test_delivery_missing_and_failed(auth):
    app=FastAPI()
    install_jetstream(app,auth)
    client=TestClient(app)
    tid=client.post("/api/teams",json={"name":"No delivery"}).json()["id"]
    assert client.post(f"/api/teams/{tid}/invitations",json={"email":"member@example.test"}).status_code==503
    assert client.get(f"/api/account/team-roster/{tid}/invitations").json()["invitations"]==[]
    def fail(email,token):
        raise RuntimeError("private SMTP credentials "+token)
    app2=FastAPI()
    install_jetstream(app2,auth,deliver=fail)
    response=TestClient(app2).post(f"/api/teams/{tid}/invitations",json={"email":"member@example.test"})
    assert response.status_code==503
    assert "private SMTP" not in response.text

def test_authentication_and_prefix(auth):
    def denied():
        raise HTTPException(401,"Authentication required")
    auth.current_user=denied
    app=FastAPI()
    install_jetstream(app,auth,prefix="/internal/v1")
    client=TestClient(app)
    for path in ("/teams","/account/active-team","/account/team-roster/teams"):
        assert client.get("/internal/v1"+path).status_code==401
    with pytest.raises(ValueError):
        install_jetstream(FastAPI(),auth,prefix="/invalid/")

def test_smtp_invite_fragment(monkeypatch):
    import pyweb.password_recovery as mail
    for k,v in {"MAIL_HOST":"smtp.example.test","MAIL_FROM_ADDRESS":"noreply@example.test","TEAM_INVITATION_URL":"https://app.example.test/invitations","MAIL_ENCRYPTION":"starttls"}.items():
        monkeypatch.setenv(k,v)
    for k in ("MAIL_USERNAME","MAIL_PASSWORD"):
        monkeypatch.delenv(k,raising=False)
    messages=[]
    class SMTP:
        def __init__(self,*args,**kwargs): pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def starttls(self,**kwargs):pass
        def send_message(self,message):messages.append(message)
    monkeypatch.setattr(mail.smtplib,"SMTP",SMTP)
    deliver=smtp_delivery_from_env(purpose="team-invitation")
    deliver("member@example.test","a"*43)
    assert messages[0]["Subject"]=="You have been invited to a team"
    from urllib.parse import urlsplit,parse_qs
    assert len(messages)==1
    assert messages[0]["To"]=="member@example.test"
    body=messages[0].get_content()
    links=[line for line in body.splitlines() if line.startswith("https://")]
    assert links==["https://app.example.test/invitations#invitation="+"a"*43]
    link=urlsplit(links[0])
    assert (link.scheme,link.netloc,link.path)==("https","app.example.test","/invitations")
    assert not link.query
    assert parse_qs(link.fragment,strict_parsing=True)=={"invitation":["a"*43]}
    assert "#token=" not in body
    assert "Invitation token: "+"a"*43 in body
    assert "24 hours" in body

    for invalid in ("a"*42,"a"*44,"a"*42+"?",None):
        with pytest.raises(ValueError,match="Invalid action token"):
            deliver("member@example.test",invalid)
    assert len(messages)==1
