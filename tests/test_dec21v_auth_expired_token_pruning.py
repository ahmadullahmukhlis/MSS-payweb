import pytest
from pyweb.database import Database
from pyweb.auth import User,Token
from pyweb import auth_expired_token_pruning as p
@pytest.fixture
def db():
    d=Database("sqlite://");User.__table__.create(d.engine);Token.__table__.create(d.engine)
    with d.transaction() as s:
        u=User.create(s,email="cleanup@example.org",password_hash="unused")
        s.add_all([Token(digest="a"*64,user_id=u.id,expires=10),Token(digest="b"*64,user_id=u.id,expires=20)])
    try: yield d
    finally: d.dispose()
def test_cutoff(): assert p.cleanup_cutoff(lambda:10.5)==10
def test_user():
    with pytest.raises(ValueError): p.cleanup_user(True)
def test_conditions(): assert len(p.cleanup_conditions(10,1))==2
def test_count(db): assert p.expired_token_count(db,clock=lambda:10)==1
def test_plan(db): assert p.expired_token_plan(db,limit=1,clock=lambda:20)["remaining"]==1
def test_users(db): assert p.expired_token_users(db,clock=lambda:10)=={1:1}
def test_rounds(db): assert p.prune_token_rounds(db,limit=1,rounds=2,clock=lambda:20)["deleted"]==2
def test_authorized(db):
    with pytest.raises(PermissionError): p.prune_tokens_authorized(db,actor=1,authorize=lambda *a:True)
def test_oldest(db): assert p.expired_token_oldest(db,clock=lambda:20)==10
def test_report(db): assert p.expired_token_cleanup_report(db,clock=lambda:10)["oldest_expiry"]==10
