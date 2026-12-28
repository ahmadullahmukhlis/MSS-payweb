import pytest
from pyweb.database import Database
from pyweb.auth import User,Token
from pyweb import auth_expired_token_pruning as m
@pytest.fixture
def setup():
    db=Database("sqlite://")
    User.__table__.create(db.engine);Token.__table__.create(db.engine)
    with db.transaction() as s:
        a=User.create(s,email="a@example.org",password_hash="unused").id
        b=User.create(s,email="b@example.org",password_hash="unused").id
        s.add_all([Token(digest=k*64,user_id=u,expires=t) for k,u,t in (("a",a,1),("b",a,2),("c",b,3),("d",b,20))])
    yield db,a,b
    db.engine.dispose()
def test_scoped_multiuser_dry_run_and_budget(setup):
    db,a,b=setup
    options=dict(actor=1,authorize=lambda *_:True,clock=lambda:10,total_limit=2)
    preview=m.prune_users_authorized(db,[a,b],dry_run=True,**options)
    assert preview["counts"]=={a:2,b:0}
    assert m.expired_token_count(db,clock=lambda:10)==3
    assert m.prune_users_authorized(db,[a,b],confirmed=True,**options)["total"]==2
    assert m.expired_token_count(db,clock=lambda:10)==1
def test_all_users_authorized_before_delete(setup):
    db,a,b=setup
    with pytest.raises(PermissionError):m.prune_users_authorized(db,[a,b],actor=1,authorize=lambda _,u:u==a,confirmed=True,clock=lambda:10)
    assert m.expired_token_count(db,clock=lambda:10)==3
def test_invalid_inventory_and_limit_preflight(setup):
    db,a,b=setup
    for ids in ([a,a],[None],[True]):
        with pytest.raises(ValueError):m.prune_users_authorized(db,ids,actor=1,authorize=lambda *_:True,dry_run=True)
    with pytest.raises(ValueError):m.prune_tokens_authorized(db,actor=1,authorize=lambda *_:pytest.fail("auth"),confirmed=True,limit=0)
def test_report_single_cutoff(setup):
    db,a,b=setup;calls=[]
    def clock():calls.append(1);return 10
    report=m.expired_token_cleanup_report(db,user_id=a,limit=1,clock=clock)
    assert report=={"cutoff":10,"eligible":2,"batch":1,"remaining":1,"oldest_expiry":1} and calls==[1]
def test_chunked_delete(setup):
    db,a,b=setup
    with db.transaction() as s:s.add_all([Token(digest=f"{i:064x}",user_id=a,expires=1) for i in range(501)])
    assert m.prune_tokens(db,user_id=a,clock=lambda:10,limit=1000)==503
