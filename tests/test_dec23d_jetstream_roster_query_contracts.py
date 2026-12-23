from pyweb.jetstream_member_pages import *
import pytest
from types import SimpleNamespace
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.teams import Team,TeamMember
@pytest.fixture
def service():
    e=create_engine("sqlite://")
    from pyweb.database import Model
    Model.metadata.create_all(e,tables=[Team.__table__,TeamMember.__table__])
    class DB:
        @contextmanager
        def transaction(self):
            with Session(e) as s,s.begin(): yield s
    db=DB()
    with db.transaction() as s:
        s.add(Team(id=1,owner_id=1,name="test"));s.add_all([TeamMember(team_id=1,user_id=2,role="admin"),TeamMember(team_id=1,user_id=3,role="member")])
    yield Teams(db)
    e.dispose()

def test_roster_role():
    assert roster_role("admin")=="admin"

def test_roster_identity():
    assert roster_identity(1)==1

def test_roster_role_page(service):
    assert roster_role_page(service,1,1,role="admin")["members"]==[{"user_id":2,"role":"admin"}]

def test_roster_counts(service):
    assert roster_counts(service,1,1)=={"owner":1,"admin":1,"member":1}

def test_roster_total(service):
    assert roster_total(service,1,1)==3

def test_roster_member_role(service):
    assert roster_member_role(service,1,1,3)=="member"

def test_roster_require_member(service):
    assert roster_require_member(service,1,1,2)["role"]=="admin"

def test_roster_selected_roles(service):
    assert roster_selected_roles(service,1,1,[1,2,9])=={1:"owner",2:"admin",9:None}

def test_roster_report(service):
    assert roster_report(service,1,1)["total"]==3

def test_roster_require_roles(service):
    assert roster_require_roles(service,1,1,{"admin":1})["total"]==3
