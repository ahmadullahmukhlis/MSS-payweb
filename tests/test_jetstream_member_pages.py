import pytest
from fastapi import HTTPException
from pyweb import Database
from pyweb.auth import User
from pyweb.teams import Team,TeamMember,Teams
from pyweb.jetstream_member_pages import member_page

def test_member_pages_require_membership():
    db=Database("sqlite://")
    for m in (User,Team,TeamMember):m.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([User(id=i,email=f"u{i}@example.test",password_hash="x") for i in range(1,5)]);s.flush()
            s.add(Team(id=1,owner_id=1,name="Demo"));s.flush()
            s.add_all([TeamMember(team_id=1,user_id=2,role="member"),TeamMember(team_id=1,user_id=3,role="admin")])
        service=Teams(db)
        assert member_page(service,2,1,limit=1)=={"owner_id":1,"members":[{"user_id":2,"role":"member"}],"next_after":2}
        assert member_page(service,1,1,after=2)["members"]==[{"user_id":3,"role":"admin"}]
        with pytest.raises(HTTPException):member_page(service,4,1)
    finally:db.engine.dispose()
