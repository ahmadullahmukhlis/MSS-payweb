from types import SimpleNamespace
import time
import pytest
from sqlalchemy import select,func
from pyweb.auth import User
from pyweb.database import Database
from pyweb.passkeys import Passkeys,Passkey,Ceremony

@pytest.fixture
def service(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"ceremonies.db"))
    for model in (User,Passkey,Ceremony):model.__table__.create(db.engine)
    with db.transaction() as s:s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
    yield Passkeys(db,"localhost","http://localhost",backend=SimpleNamespace(options_to_json=lambda value:value))
    db.dispose()

def count(service,uid,purpose):
    with service.db.transaction() as s:return s.scalar(select(func.count()).select_from(Ceremony).where(Ceremony.user_id==uid,Ceremony.purpose==purpose))

def test_per_owner_purpose_limit_and_expiry(service):
    tokens=[service._start(1,"register")[0] for _ in range(10)]
    with pytest.raises(ValueError):service._start(1,"register")
    service._start(1,"login");service._start(2,"register")
    assert count(service,1,"register")==10
    with service.db.transaction() as s:s.get(Ceremony,service.digest(tokens[0])).expires=int(time.time())-1
    service._start(1,"register")
    assert count(service,1,"register")==10
    with service.db.transaction() as s:assert s.get(Ceremony,service.digest(tokens[0])) is None
    assert service.cancel_ceremonies(1,"register")==10
    assert count(service,1,"login")==count(service,2,"register")==1

def test_exact_compensation_and_owner_scope(service):
    old,_=service._start(1,"register")
    raw,_=service._start(1,"register")
    assert not service.discard_ceremony(2,"register",raw)
    assert not service.discard_ceremony(1,"login",raw)
    with pytest.raises(ValueError):service._options_json(1,"register",raw,lambda:"[]")
    assert count(service,1,"register")==1
    assert service.discard_ceremony(1,"register",old)
    assert not service.discard_ceremony(1,"register",old)

@pytest.mark.parametrize("response",["invalid","[]" ," "*65537,{}])
def test_bad_options_clean_up(service,response):
    raw,_=service._start(1,"login")
    with pytest.raises((ValueError,TypeError)):service._options_json(1,"login",raw,lambda:response)
    assert count(service,1,"login")==0

def test_valid_options_preserve_ceremony(service):
    raw,_=service._start(1,"login")
    assert service._options_json(1,"login",raw,lambda:'{"challenge":"value"}')==(raw,'{"challenge":"value"}')
    assert count(service,1,"login")==1
