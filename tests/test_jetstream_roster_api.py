import time
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import User
from pyweb.teams import Teams,Team,TeamMember,TeamInvite
from pyweb.jetstream_roster_api import roster_router
def test_roster_membership_and_owner_only_invites(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"teams.db"))
    for m in (User,Team,TeamMember,TeamInvite):m.__table__.create(db.engine)
    app=FastAPI()
    def current(x_user:int=Header(0)):return {"id":x_user}
    app.include_router(roster_router(Teams(db),current))
    try:
        with db.transaction() as s:
            s.add_all([User(id=i,email=f"u{i}@example.test",password_hash="x") for i in (1,2,3)]);s.flush()
            s.add(Team(id=1,owner_id=1,name="Team"));s.flush()
            s.add(TeamMember(team_id=1,user_id=2,role="member"))
            s.add(TeamInvite(digest="a"*64,team_id=1,email="invite@example.test",role="member",expires=int(time.time())+100))
        with TestClient(app) as c:
            root="/account/team-roster/1"
            assert c.get(root+"/members").status_code==401
            assert c.get(root+"/members",headers={"x-user":"3"}).status_code==403
            assert c.get(root+"/members",headers={"x-user":"2"}).json()["owner_id"]==1
            assert c.get(root+"/invitations",headers={"x-user":"2"}).status_code==403
            r=c.get(root+"/invitations",headers={"x-user":"1"})
            assert r.json()["invitations"][0]["email"]=="invite@example.test" and "a"*64 not in r.text
    finally:db.engine.dispose()
