
import time
from pyweb.auth import User
from pyweb.database import Database
from pyweb.security import BrowserSession,Sessions,digest

def test_owner_scoped_inventory():
    db=Database("sqlite://")
    User.__table__.create(db.engine)
    BrowserSession.__table__.create(db.engine)
    now=int(time.time())
    try:
        with db.transaction() as s:
            for uid in (1,2):
                User.create(s,id=uid,email=f"u{uid}@example.test",password_hash="test")
            for token,uid,expiry in [("a"*43,1,now+60),("b"*43,1,now-60),("c"*43,2,now+120)]:
                s.add(BrowserSession(digest=digest(token),user_id=uid,csrf="0"*64,expires=expiry))
        sessions=Sessions(db)
        assert sessions.total_count(1)==2
        assert sessions.latest_active_expiry(1)==now+60
        assert sessions.account_inventory([1,2,3])=={1:{"total":2,"active":1,"expired":1},2:{"total":1,"active":1,"expired":0},3:{"total":0,"active":0,"expired":0}}
        assert sessions.active_user_page(limit=1)=={"users":(1,),"next_cursor":1}
        assert sessions.expired_user_page()["users"]==(1,)
        assert sessions.expires_within(1,90)==1
        assert sessions.active_token(1,"a"*43)
        assert not sessions.active_token(2,"a"*43)
        assert sessions.revoke_tokens(1,["c"*43])==0
        assert sessions.prune_user_batch(1)=={"removed":1,"more":False}
        assert sessions.revoke_expiring(1,90)==1
        assert sessions.active_count(2)==1
    finally:
        db.dispose()
