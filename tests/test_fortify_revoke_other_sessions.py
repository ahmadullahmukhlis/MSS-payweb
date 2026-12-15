import time
from types import SimpleNamespace
import pytest
from pyweb import Database
from pyweb.auth import User
from pyweb.security import BrowserSession,digest
from pyweb.fortify_sessions import Sessions

def test_revoke_others_preserves_current_and_foreign_sessions():
    db=Database("sqlite://")
    for model in (User,BrowserSession):model.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([User(id=i,email=f"user{i}@example.test",password_hash="x") for i in (1,2)])
            s.flush()
            for uid,raw in [(1,"current"),(1,"other"),(2,"foreign")]:
                s.add(BrowserSession(digest=digest(raw),user_id=uid,csrf=digest("csrf"),expires=int(time.time())+100))
        service=Sessions(SimpleNamespace(db=db),b"x"*32)
        with pytest.raises(PermissionError):service.revoke_others({"id":1},"foreign")
        assert service.revoke_others({"id":1},"current")==1
        assert service.revoke_others({"id":1},"current")==0
        with db.transaction() as s:
            assert {r.digest for r in s.query(BrowserSession)}=={digest("current"),digest("foreign")}
    finally:db.engine.dispose()
