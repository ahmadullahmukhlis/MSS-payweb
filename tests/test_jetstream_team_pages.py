from pyweb import Database
from pyweb.auth import User
from pyweb.teams import Teams,Team,TeamMember
from pyweb.jetstream_team_pages import team_page
def test_owned_and_member_teams_are_paginated():
    db=Database("sqlite://")
    for model in (User,Team,TeamMember):model.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([User(id=i,email=f"u{i}@example.test",password_hash="x") for i in (1,2)]);s.flush()
            s.add_all([Team(id=1,owner_id=1,name="Owned"),Team(id=2,owner_id=2,name="Member"),Team(id=3,owner_id=2,name="Private")]);s.flush()
            s.add(TeamMember(team_id=2,user_id=1,role="admin"))
        service=Teams(db)
        first=team_page(service,1,limit=1)
        assert first["teams"][0]["role"]=="owner" and first["next_after"]==1
        second=team_page(service,1,after=1)
        assert second=={"teams":[{"id":2,"name":"Member","owner_id":2,"role":"admin"}],"next_after":None}
    finally:db.engine.dispose()
