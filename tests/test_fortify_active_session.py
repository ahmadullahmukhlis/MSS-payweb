import time
from types import SimpleNamespace
import pytest
from pyweb import Database
from pyweb.auth import User
from pyweb.security import BrowserSession,digest
from pyweb.fortify_sessions import Sessions

def setup():
    db=Database("sqlite://")
    for model in (User,BrowserSession):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([User(id=1,email="one@example.org",password_hash="x"),
                   User(id=2,email="two@example.org",password_hash="x")])
        s.flush()
        now=int(time.time())
        for uid,raw,expiry in ((1,"current",now+120),(1,"other",now+120),
                              (1,"expired",now-10),(2,"foreign",now+120)):
            s.add(BrowserSession(digest=digest(raw),user_id=uid,csrf=digest("csrf"),expires=expiry))
    return db,Sessions(SimpleNamespace(db=db),b"x"*32)

@pytest.mark.parametrize("raw",["","missing","foreign","expired","x"*257])
def test_current_session_required(raw):
    db,service=setup()
    user={"id":1}
    handle=next(row["handle"] for row in service.list(user,"current") if not row["current"])
    with pytest.raises(PermissionError):service.list(user,raw)
    with pytest.raises(PermissionError):service.revoke(user,raw,handle)
    with pytest.raises(PermissionError):service.revoke_others(user,raw)
    assert len(service.list(user,"current"))==2

def test_stale_current_and_expired_target():
    db,service=setup()
    user={"id":1}
    expired=service.signer.sign(["session",1,digest("expired")])
    assert not service.revoke(user,"current",expired)
    target=next(row["handle"] for row in service.list(user,"current") if not row["current"])
    with db.transaction() as s:
        s.delete(s.get(BrowserSession,digest("current")))
    with pytest.raises(PermissionError):service.revoke(user,"current",target)
    assert len(service.list(user,"other"))==1

def test_invalid_signed_identity():
    db,service=setup()
    for value in (True,"1"):
        with pytest.raises(ValueError):
            service.revoke({"id":1},"current",service.signer.sign(["session",value,digest("other")]))
