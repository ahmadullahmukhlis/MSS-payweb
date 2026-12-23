import pytest
from pyweb.database import Database
from pyweb.auth import User
from pyweb.security import BrowserSession
from pyweb import browser_session_retention as m
@pytest.fixture
def db():
    db=Database('sqlite://')
    User.__table__.create(db.engine)
    BrowserSession.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"test{i}@example.test",password_hash="test") for i in (1,2)])
        s.flush()
        for i,u,t in [(1,1,10),(2,1,30),(3,2,10)]:
            s.add(BrowserSession(digest=str(i)*64,user_id=u,csrf='x'*64,expires=t))
    try:yield db
    finally:db.dispose()

def test_retention_cutoff(db):
    assert m.retention_cutoff(20)==20

def test_retention_scope(db):
    assert len(m.retention_scope(now=20,user_id=1))==2

def test_expired_session_count(db):
    assert m.expired_session_count(db,now=20,user_id=1)==1

def test_expired_owner_page(db):
    assert m.expired_owner_page(db,now=20,limit=1)['next_after']==1

def test_oldest_expiration(db):
    assert m.oldest_expiration(db,now=20)==10

def test_expired_age(db):
    assert m.expired_age(db,now=20)==10

def test_retention_report(db):
    assert m.retention_report(db,now=20)['expired']==2

def test_prune_session_batches(db):
    assert m.prune_session_batches(db,now=20,limit=1,max_batches=2)['removed']==2

def test_require_retention_budget(db):
    with pytest.raises(RuntimeError):m.require_retention_budget(db,1,now=20)

def test_prune_owner_sessions(db):
    assert m.prune_owner_sessions(db,1,actor='admin',authorize=lambda *a:True,now=20)['removed']==1
    assert m.expired_session_count(db,now=20)==1
