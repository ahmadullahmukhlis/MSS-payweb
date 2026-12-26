from types import SimpleNamespace
import pytest
from pyweb.database import Database
from pyweb.auth import User
from pyweb.accounts import AccountState
from pyweb.passkeys import Passkeys,Passkey,Ceremony
from pyweb.security import BrowserSession

@pytest.fixture
def setup(tmp_path):
    pytest.importorskip("webauthn")
    db=Database("sqlite:///"+str(tmp_path/"atomic.db"))
    for model in (User,AccountState,Passkey,Ceremony,BrowserSession):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(User(id=1,email="one@example.test",password_hash="original"))
        s.flush()
        s.add_all([AccountState(user_id=1),Passkey(id="key",user_id=1,public_key=b"public",sign_count=1)])
    backend=SimpleNamespace(verify_authentication_response=lambda **kwargs:SimpleNamespace(new_sign_count=2))
    service=Passkeys(db,"localhost","http://localhost",backend=backend)
    yield db,service,backend
    db.dispose()

def start(service):
    with service.db.transaction() as s:version=service._account_version(s,1)
    return service._start(1,"login",version=version)[0]

def test_session_callback_and_counter_commit(setup):
    db,service,_=setup
    raw=start(service)
    def callback(s,uid):
        assert uid==1
        s.add(BrowserSession(digest="a"*64,user_id=uid,csrf="b"*64,expires=2000000000))
        return "issued"
    assert service.authenticate(1,raw,{"id":"key"},bound=True,on_verified=callback)=="issued"
    with db.transaction() as s:
        assert s.get(Passkey,"key").sign_count==2
        assert s.get(BrowserSession,"a"*64).user_id==1
    with pytest.raises(ValueError):service.authenticate(1,raw,{"id":"key"},bound=True)

def test_callback_failure_rolls_back_counter_and_session(setup):
    db,service,_=setup
    raw=start(service)
    def callback(s,uid):
        s.add(BrowserSession(digest="a"*64,user_id=uid,csrf="b"*64,expires=2000000000))
        raise ValueError("Denied")
    with pytest.raises(ValueError):service.authenticate(1,raw,{"id":"key"},bound=True,on_verified=callback)
    with db.transaction() as s:
        assert s.get(Passkey,"key").sign_count==1
        assert s.get(BrowserSession,"a"*64) is None
    with pytest.raises(ValueError):service.authenticate(1,raw,{"id":"key"},bound=True)

@pytest.mark.parametrize("counter",[True,-1,1,2**31])
def test_invalid_counter_does_not_issue_session(setup,counter):
    db,service,backend=setup
    backend.verify_authentication_response=lambda **kw:SimpleNamespace(new_sign_count=counter)
    with pytest.raises(ValueError):
        service.authenticate(1,start(service),{"id":"key"},bound=True,on_verified=lambda *a:pytest.fail("must not issue"))
    with db.transaction() as s:assert s.get(Passkey,"key").sign_count==1

def test_changed_mfa_rejects_login(setup):
    db,service,_=setup
    raw=start(service)
    with db.transaction() as s:s.get(AccountState,1).mfa_secret="changed"
    with pytest.raises(ValueError):service.authenticate(1,raw,{"id":"key"},bound=True,on_verified=lambda *a:pytest.fail("must not issue"))

def test_revoked_key_rejects_login(setup):
    db,service,_=setup
    raw=start(service)
    with db.transaction() as s:s.delete(s.get(Passkey,"key"))
    with pytest.raises(ValueError):service.authenticate(1,raw,{"id":"key"},bound=True,on_verified=lambda *a:pytest.fail("must not issue"))
