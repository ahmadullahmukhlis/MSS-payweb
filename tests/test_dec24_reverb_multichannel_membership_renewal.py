from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.broadcast_shared_presence import (
    Presence,PresenceMember,presence_renew_fleet,presence_leave_fleet,
)

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        PresenceMember.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def service():
    db=DB()
    with db.transaction() as s:
        for channel,connection,subject,expires in [
            ("a","1","u",110),("b","1","u",120),
            ("a","2","other",130),("b","2","u",100)]:
            s.add(PresenceMember(channel=channel,connection=connection,subject=subject,expires=expires))
    yield Presence(db,lambda *a:True,clock=lambda:100)
    db.engine.dispose()

def test_shared_expiry_and_owner_scope(service):
    assert presence_renew_fleet(service,1,"u",[("a","1"),("b","1")],ttl=30)=={"renewed":2,"expires":130}
    with service.db.transaction() as s:
        assert s.get(PresenceMember,("a","1")).expires==130
        assert s.get(PresenceMember,("b","1")).expires==130
        assert s.get(PresenceMember,("b","2")).expires==100

@pytest.mark.parametrize("missing",[("a","2"),("b","2"),("a","missing")])
def test_failed_renew_rolls_back(service,missing):
    with pytest.raises(LookupError):
        presence_renew_fleet(service,1,"u",[("a","1"),missing])
    with service.db.transaction() as s:assert s.get(PresenceMember,("a","1")).expires==110

def test_release_rolls_back_then_succeeds(service):
    with pytest.raises(LookupError):
        presence_leave_fleet(service,1,"u",[("a","1"),("a","2")],confirmed=True)
    assert presence_leave_fleet(service,1,"u",[("a","1"),("b","1")],confirmed=True)=={"removed":2}
    with service.db.transaction() as s:
        assert s.get(PresenceMember,("a","2")) is not None

def test_denial_and_invalid_inventory_before_query(service):
    service.authorize=lambda user,channel,subject:channel=="a"
    before=service.db.calls
    with pytest.raises(PermissionError):
        presence_renew_fleet(service,1,"u",[("a","1"),("b","1")])
    with pytest.raises(ValueError):
        presence_renew_fleet(service,1,"u",[("a","1"),("a","1")])
    assert service.db.calls==before
