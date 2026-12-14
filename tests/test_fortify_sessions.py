import time
from types import SimpleNamespace
import pytest
from pyweb import Database
from pyweb.auth import User
from pyweb.security import BrowserSession,digest
from pyweb.fortify_sessions import Sessions
def test_owner_scoped_session_revoke():
    db=Database("sqlite://")
    for m in (User,BrowserSession):m.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.add_all([User(id=1,email="a@example.test",password_hash="x"),User(id=2,email="b@example.test",password_hash="x")]);s.flush()
            for uid,raw in [(1,"current"),(1,"other"),(2,"foreign")]:s.add(BrowserSession(digest=digest(raw),user_id=uid,csrf=digest("csrf"),expires=int(time.time())+100))
        service=Sessions(SimpleNamespace(db=db),b"x"*32)
        rows=service.list({"id":1},"current")
        assert len(rows)==2
        target=next(r["handle"] for r in rows if not r["current"])
        with pytest.raises(ValueError):service.revoke({"id":2},"foreign",target)
        with pytest.raises(ValueError):service.revoke({"id":1},"current",next(r["handle"] for r in rows if r["current"]))
        assert service.revoke({"id":1},"current",target)
        assert len(service.list({"id":2},"foreign"))==1
    finally:db.engine.dispose()
