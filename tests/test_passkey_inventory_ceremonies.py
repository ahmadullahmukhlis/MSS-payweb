import time
import pytest
from pyweb.auth import User
from pyweb.database import Database
from pyweb.passkeys import Passkeys,Passkey,Ceremony

@pytest.fixture
def service():
    db=Database("sqlite://")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,Passkey.__table__,Ceremony.__table__])
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
        s.flush()
        s.add_all([Passkey(id="a",user_id=1,public_key=b"key",sign_count=0),Passkey(id="b",user_id=1,public_key=b"key",sign_count=0),Passkey(id="c",user_id=2,public_key=b"key",sign_count=0)])
    yield Passkeys(db,"localhost","http://localhost",backend=object())
    db.dispose()

def test_inventory(service):
    assert service.count(1)==2
    assert service.inventory(1,limit=1)=={"data":[{"id":"a"}],"next_after":"a"}
    assert service.inventory(1,after="a")=={"data":[{"id":"b"}],"next_after":None}
    assert service.inventory(2)["data"]==[{"id":"c"}]
    for kw in ({"limit":0},{"limit":True},{"after":"!"}):
        with pytest.raises(ValueError):service.inventory(1,**kw)

def test_ceremony_bound_to_identity_and_purpose(service):
    raw,challenge=service._start(1,"register")
    for uid,purpose in ((2,"register"),(1,"login"),(True,"register")):
        with pytest.raises(ValueError):service._consume(uid,purpose,raw)
    assert service._consume(1,"register",raw)==challenge
    with pytest.raises(ValueError):service._consume(1,"register",raw)
    for raw in ("x",None):
        with pytest.raises(ValueError):service._consume(1,"login",raw)

def test_cancel_and_prune(service):
    raw,_=service._start(1,"register")
    other,_=service._start(2,"register")
    login,_=service._start(1,"login")
    assert service.cancel_ceremonies(1,"register")==1
    assert service.cancel_ceremonies(1,"register")==0
    with service.db.transaction() as s:
        for value in (other,login):s.get(Ceremony,service.digest(value)).expires=int(time.time())-1
    assert service.prune_ceremonies(limit=1)=={"removed":1,"more":True}
    assert service.prune_ceremonies(limit=1)=={"removed":1,"more":False}
    with pytest.raises(ValueError):service.prune_ceremonies(limit=501)

def test_malformed_credential_does_not_consume_ceremony(service):
    raw,challenge=service._start(1,"login")
    with pytest.raises(ValueError):service.authenticate(1,raw,{"id":"!"})
    assert service._consume(1,"login",raw)==challenge
