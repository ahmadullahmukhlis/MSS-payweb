import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from contextlib import contextmanager
from pyweb.jetstream_team_pages import *
from pyweb.auth import User

@pytest.fixture
def service():
    e=create_engine("sqlite://")
    for table in (User.__table__,Team.__table__,TeamMember.__table__): table.create(e)
    class DB:
        @contextmanager
        def transaction(self):
            with Session(e) as s,s.begin(): yield s
    t=Teams(DB())
    with t.db.transaction() as s:
        s.add_all([Team(id=1,owner_id=1,name="own"),Team(id=2,owner_id=2,name="admin"),Team(id=3,owner_id=2,name="other")])
        s.add(TeamMember(team_id=2,user_id=1,role="admin"))
    yield t
    e.dispose()

def test_identity():
    with pytest.raises(ValueError): team_identity(True)

def test_roles():
    assert team_role_selection(["owner"])==("owner",)

def test_query(service):
    with service.db.transaction() as s: assert len(s.execute(team_access_query(service,1)).all())==2

def test_page(service):
    assert team_role_page(service,1,roles=["admin"])["teams"][0]["id"]==2

def test_counts(service):
    assert team_role_counts(service,1)=={"owner":1,"admin":1,"member":0}

def test_role(service):
    assert team_access_role(service,1,3) is None

def test_require(service):
    with pytest.raises(PermissionError): team_require_roles(service,1,2,["owner"])

def test_selected(service):
    assert team_selected_roles(service,1,[1,2,3])=={1:"owner",2:"admin",3:None}

def test_pages(service):
    assert len(list(team_role_pages(service,1,limit=1)))==2

def test_collect(service):
    assert not team_collect_roles(service,1,limit=1,max_pages=1)["complete"]
