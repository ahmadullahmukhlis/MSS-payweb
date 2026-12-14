import pytest
from fastapi import HTTPException
from pyweb import Database
from pyweb.auth import User
from pyweb.teams import Team,TeamMember,TeamInvite,Teams
from pyweb.jetstream_invite_inventory import pending_invites

def test_invite_inventory_no_digests():
    db=Database("sqlite://")
    for m in (User,Team,TeamMember,TeamInvite):m.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([User(id=i,email=f"u{i}@example.test",password_hash="x") for i in (1,2)]);s.flush()
            s.add(Team(id=1,owner_id=1,name="Demo"));s.flush()
            s.add(TeamMember(team_id=1,user_id=2,role="admin"))
            for i,email,expiry in [(1,"a@example.test",101),(2,"b@example.test",100),(3,"c@example.test",110)]:
                s.add(TeamInvite(digest=f"{i:064x}",team_id=1,email=email,role="member",expires=expiry))
        service=Teams(db)
        page=pending_invites(service,1,1,limit=1,now=100)
        assert page=={"invitations":[{"email":"a@example.test","role":"member","expires":101}],"next_after":"a@example.test"}
        assert pending_invites(service,1,1,after=page["next_after"],now=100)["invitations"][0]["email"]=="c@example.test"
        with pytest.raises(HTTPException):pending_invites(service,2,1,now=100)
    finally:db.engine.dispose()
