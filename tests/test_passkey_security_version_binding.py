import pytest
from pyweb.database import Database
from pyweb.auth import User
from pyweb.accounts import AccountState
from pyweb.passkeys import Passkeys,Passkey,Ceremony

@pytest.fixture
def service(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"passkeys.db"))
    for model in (User,AccountState,Passkey,Ceremony):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(User(id=1,email="one@example.test",password_hash="original"))
        s.flush()
        s.add(AccountState(user_id=1))
    yield Passkeys(db,"localhost","http://localhost",backend=object())
    db.dispose()

def version(service):
    with service.db.transaction() as s:return service._account_version(s,1)

def test_bound_challenge_is_random_and_version_not_returned(service):
    v=version(service)
    raw,challenge=service._start(1,"register",version=v)
    assert len(challenge)==32
    with service.db.transaction() as s:
        assert s.get(Ceremony,service.digest(raw)).challenge==challenge+v
    assert service._consume(1,"register",raw,bound=True)==(challenge,v)
    with pytest.raises(ValueError):service._consume(1,"register",raw,bound=True)

@pytest.mark.parametrize("field,value",[("email","new@example.test"),("password_hash","changed")])
def test_changed_account_rejects_old_ceremony(service,field,value):
    v=version(service);raw,_=service._start(1,"register",version=v)
    with service.db.transaction() as s:setattr(s.get(User,1),field,value)
    with pytest.raises(ValueError):service._consume(1,"register",raw,bound=True)
    with pytest.raises(ValueError):service._start(1,"register",version=v)

def test_mfa_changes_invalidate_bound_ceremony(service):
    raw,_=service._start(1,"register",version=version(service))
    with service.db.transaction() as s:s.get(AccountState,1).mfa_secret="new-mfa"
    with pytest.raises(ValueError):service._consume(1,"register",raw,bound=True)

def test_unbound_ceremony_cannot_enter_bound_route(service):
    raw,_=service._start(1,"register")
    with pytest.raises(ValueError):service._consume(1,"register",raw,bound=True)
    raw,_=service._start(1,"register",version=version(service))
    with pytest.raises(ValueError):service._consume(1,"register",raw)

def test_invalid_version_does_not_create_row(service):
    for v in (b"short","invalid",b"x"*32):
        with pytest.raises(ValueError):service._start(1,"register",version=v)
    with service.db.transaction() as s:
        from sqlalchemy import select,func
        assert s.scalar(select(func.count()).select_from(Ceremony))==0
