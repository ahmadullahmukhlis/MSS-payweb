from types import SimpleNamespace
import time
import pytest
from pyweb import Database
from pyweb.auth import User
from pyweb.security import BrowserSession
from pyweb.oauth import OAuthGrant
from pyweb.passport_connections import Connections

@pytest.fixture
def service():
    db=Database("sqlite://")
    for model in (User,BrowserSession,OAuthGrant):model.__table__.create(db.engine)
    with db.transaction() as s:
        for uid in (1,2):
            s.add(User(id=uid,email=f"{uid}@example.org",password_hash="x"))
        s.flush()
        for uid in (1,2):
            s.add(BrowserSession(digest=str(uid)*64,user_id=uid,csrf="x",expires=int(time.time())+1000))
        s.flush()
        for n,(uid,client,kind) in enumerate([(1,"a","access"),(1,"a","refresh"),(1,"b","access"),(2,"a","access"),(1,"removed","access")]):
            s.add(OAuthGrant(digest=str(n),kind=kind,client_id=client,session_id=str(uid)*64,redirect_uri="https://example.org",challenge="x",expires=int(time.time())+1000))
    yield Connections(SimpleNamespace(db=db,clients={c:SimpleNamespace(name=c.upper()) for c in ("a","b")}))
    db.engine.dispose()

def test_page_filters_removed_clients_and_paginates(service):
    first=service.page(1,limit=1)
    assert first["data"][0]["client_id"]=="a"
    assert first["next_after"]=="a"
    assert service.page(1,after="a")["data"][0]["client_id"]=="b"

def test_batch_revokes_only_owner_all_grant_kinds(service):
    assert service.disconnect_many(1,["a","b"],actor=1,authorize=lambda *a:True)["revoked"]==3
    assert service.page(1)["data"]==[]
    assert service.page(2)["data"][0]["client_id"]=="a"

def test_denial_and_duplicate_preserve_grants(service):
    with pytest.raises(PermissionError):
        service.disconnect_many(1,["a","b"],actor=1,authorize=lambda a,op,c:c=="a")
    with pytest.raises(ValueError):
        service.disconnect_many(1,["a","a"],actor=1,authorize=lambda *a:True)
    assert len(service.page(1)["data"])==2

def test_boolean_owner_rejected(service):
    with pytest.raises(ValueError):service.page(True)
    with pytest.raises(ValueError):service.disconnect(True,"a")
