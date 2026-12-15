from pyweb.database import Database
from pyweb.auth import User
from pyweb.security import BrowserSession
from pyweb.browser_session_retention import prune_browser_sessions
def test_bounded_cleanup_preserves_unexpired_session():
    db=Database("sqlite://")
    for model in (User,BrowserSession):model.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add(User(id=1,email="a@example.test",password_hash="x"));s.flush()
            for i,expiry in enumerate((99,100,101)):
                s.add(BrowserSession(digest=f"{i:064x}",user_id=1,csrf="x"*64,expires=expiry))
        assert prune_browser_sessions(db,limit=1,now=100)=={"removed":1,"more":True}
        assert prune_browser_sessions(db,limit=1,now=100)=={"removed":1,"more":False}
        with db.transaction() as s:assert s.get(BrowserSession,f"{2:064x}") is not None
    finally:db.engine.dispose()
