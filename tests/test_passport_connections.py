import time
from types import SimpleNamespace
from pyweb import Database
from pyweb.auth import User
from pyweb.security import BrowserSession,digest
from pyweb.oauth import OAuthGrant,PublicClient
from pyweb.passport_connections import Connections
def test_disconnect_is_owner_scoped():
    db=Database("sqlite://")
    for m in (User,BrowserSession,OAuthGrant):m.__table__.create(db.engine)
    now=int(time.time())
    try:
        with db.transaction() as s:
            for uid in (1,2):
                s.add(User(id=uid,email=f"u{uid}@example.test",password_hash="x"));s.flush()
                sid=digest(str(uid));s.add(BrowserSession(digest=sid,user_id=uid,csrf=digest("csrf"),expires=now+100));s.flush()
                s.add(OAuthGrant(digest=digest("grant"+str(uid)),kind="access",client_id="demo",session_id=sid,redirect_uri="https://example.test/cb",challenge="",expires=now+60))
        service=Connections(SimpleNamespace(db=db,clients={"demo":PublicClient("Demo","https://example.test/cb")}))
        assert service.listing(1)[0]["active_tokens"]==1
        assert service.disconnect(1,"demo")==1
        assert service.listing(1)==[] and len(service.listing(2))==1
    finally:db.engine.dispose()
