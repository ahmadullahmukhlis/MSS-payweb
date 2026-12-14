from pyweb import Database
from pyweb.auth import User
from pyweb.teams import Teams,Team,TeamInvite
from pyweb.jetstream_invite_retention import prune_invites
def test_invitation_cleanup_preserves_live_invites():
    db=Database("sqlite://")
    for m in (User,Team,TeamInvite):m.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add(User(id=1,email="owner@example.test",password_hash="x"));s.flush()
            s.add(Team(id=1,owner_id=1,name="Team"));s.flush()
            for i,expiry in enumerate([99,100,101]):
                s.add(TeamInvite(digest=f"{i:064x}",team_id=1,email=f"u{i}@example.test",role="member",expires=expiry))
        service=Teams(db)
        assert prune_invites(service,limit=1,now=100)=={"removed":1,"more":True}
        assert prune_invites(service,limit=1,now=100)=={"removed":1,"more":False}
        with db.transaction() as s:assert s.get(TeamInvite,f"{2:064x}") is not None
    finally:db.engine.dispose()
