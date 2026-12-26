import time
import pytest
from starlette.requests import Request
from pyweb.auth import Auth,User,Token
from pyweb.database import Database
from pyweb.security import BrowserSession,digest
from pyweb.recent_auth import RecentAuthentication

RAW="a"*43
CSRF="b"*43

def request(*,proof=None,method="GET",cookie=False,csrf=None):
    headers=[(b"cookie",("pyweb_session="+RAW).encode())] if cookie else [(b"authorization",("Bearer "+RAW).encode())]
    if proof:headers.append((b"x-recent-auth",proof.encode()))
    if csrf:headers.append((b"x-csrf-token",csrf.encode()))
    return Request({"type":"http","method":method,"path":"/","headers":headers})

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"proofs.db"))
    for model in (User,Token,BrowserSession):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([User(id=uid,email=f"{uid}@example.test",password_hash="unused") for uid in (1,2)])
        s.flush()
        s.add_all([Token(digest=digest(RAW),user_id=1,expires=int(time.time())+90),BrowserSession(digest=digest(RAW),user_id=1,csrf=digest(CSRF),expires=int(time.time())+60)])
    auth=Auth(db,spa_sessions=True)
    service=RecentAuthentication(auth,key=b"k"*32)
    yield db,service
    db.dispose()

def issue(db,service,**kwargs):
    with db.transaction() as s:return service.issue(request(**kwargs),s.get(User,1))

def test_live_bearer_and_expiry(setup):
    db,service=setup
    proof=issue(db,service)
    result=service.status(request(proof=proof),{"id":1})
    assert result["confirmed"] and 0<result["expires_in"]<=90
    assert not service.status(request(proof=proof),{"id":True})["confirmed"]
    assert not service.status(request(proof=proof),{"id":2})["confirmed"]
    with db.transaction() as s:s.get(Token,digest(RAW)).expires=int(time.time())-1
    assert not service.status(request(proof=proof),{"id":1})["confirmed"]

def test_cookie_csrf_and_revocation(setup):
    db,service=setup
    proof=issue(db,service,cookie=True)
    assert service.status(request(proof=proof,cookie=True),{"id":1})["confirmed"]
    assert not service.status(request(proof=proof,cookie=True,method="POST"),{"id":1})["confirmed"]
    assert service.status(request(proof=proof,cookie=True,method="POST",csrf=CSRF),{"id":1})["confirmed"]
    assert not service.status(request(proof=proof),{"id":1})["confirmed"]
    with db.transaction() as s:s.delete(s.get(BrowserSession,digest(RAW)))
    assert not service.status(request(proof=proof,cookie=True),{"id":1})["confirmed"]

@pytest.mark.parametrize("field,value",[("email","changed@example.test"),("password_hash","changed")])
def test_security_version_change(setup,field,value):
    db,service=setup
    proof=issue(db,service)
    with db.transaction() as s:setattr(s.get(User,1),field,value)
    assert not service.status(request(proof=proof),{"id":1})["confirmed"]
