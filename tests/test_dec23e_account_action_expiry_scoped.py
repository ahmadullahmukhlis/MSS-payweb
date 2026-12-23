import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.auth_account_action_revocation import *
from pyweb.auth import User

@pytest.fixture
def db():
    engine=create_engine("sqlite://")
    User.__table__.create(engine)
    AccountAction.__table__.create(engine)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(engine) as s,s.begin(): yield s
    db=DB()
    with db.transaction() as s:
        s.add_all([AccountAction(digest=str(i)*64,user_id=uid,purpose=purpose,expires=expiry) for i,uid,purpose,expiry in [(1,1,"reset-password",10),(2,1,"reset-password",50),(3,2,"reset-password",50),(4,1,"verify-email",50)]])
    yield db
    engine.dispose()

def test_id():
    assert action_user_id(1)==1
    with pytest.raises(ValueError): action_user_id(True)

def test_purposes():
    assert action_purposes(["reset-password"])==("reset-password",)
    with pytest.raises(ValueError): action_purposes(["reset-password"]*2)

def test_cutoff():
    assert action_cutoff(0)==0

def test_selected(db):
    with db.transaction() as s: assert revoke_selected_actions(s,1,["reset-password"])==2

def test_expired(db):
    with db.transaction() as s: assert revoke_expired_actions(s,1,now=10)==1

def test_active(db):
    with db.transaction() as s: assert revoke_active_actions(s,1,now=10)==2

def test_summary(db):
    with db.transaction() as s: assert action_expiry_summary(s,1,now=10)["reset-password"]=={"active":1,"expired":1}

def test_authorized(db):
    with pytest.raises(PermissionError): action_revoke_authorized(db,"admin",1,["reset-password"],lambda *a:False)
    assert action_revoke_authorized(db,"admin",1,["reset-password"],lambda *a:True)==2

def test_inventory(db):
    with db.transaction() as s: assert action_expiry_inventory(s,1,"reset-password",now=10)["expirations"]==[{"expires":50,"count":1}]

def test_no_active(db):
    with db.transaction() as s:
        with pytest.raises(RuntimeError): action_require_no_active(s,1,now=10)
        assert action_require_no_active(s,1,now=50)
