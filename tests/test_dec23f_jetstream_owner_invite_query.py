import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.jetstream_invite_inventory import *
from pyweb.teams import Team
from pyweb.auth import User

@pytest.fixture
def service():
    e=create_engine("sqlite://")
    for t in (User.__table__,Team.__table__,TeamInvite.__table__): t.create(e)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(e) as s,s.begin(): yield s
    t=Teams(DB())
    with t.db.transaction() as s:
        s.add(Team(id=1,owner_id=1,name="team"))
        s.add_all([TeamInvite(digest=str(i)*64,team_id=1,email=email,role=role,expires=expiry) for i,email,role,expiry in [(1,"a@example.com","admin",120),(2,"b@example.com","member",200),(3,"c@example.com","member",90)]])
    yield t
    e.dispose()

def test_scope(service):
    with service.db.transaction() as s:
        with pytest.raises(Exception) as err: invite_scope(service,s,2,1)
        assert err.value.status_code==403

def test_clock():
    assert invite_clock(100)==100

def test_role_counts(service):
    assert invite_role_counts(service,1,1,now=100)=={"member":1,"admin":1}

def test_expiry_counts(service):
    assert invite_expiry_counts(service,1,1,now=100)=={"active":2,"expired":1}

def test_email():
    assert invite_email(" A@Example.com ")=="a@example.com"

def test_lookup(service):
    assert invite_lookup(service,1,1,"a@example.com",now=100)["role"]=="admin"

def test_selected(service):
    assert invite_selected(service,1,1,["c@example.com"],now=100)=={"c@example.com":None}

def test_expiring(service):
    assert len(invites_expiring(service,1,1,within=20,now=100)["invitations"])==1

def test_pages(service):
    assert len(list(invite_pages(service,1,1,limit=1,now=100)))==2

def test_collect(service):
    assert not invite_collect(service,1,1,limit=1,max_pages=1,now=100)["complete"]
