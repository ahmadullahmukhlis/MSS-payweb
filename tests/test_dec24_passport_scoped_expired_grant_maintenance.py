from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import Session
from pyweb.passport_machine import MachineCredentials,MachineGrant
from pyweb.passport_machine_retention import expired_grant_selection

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        MachineGrant.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():yield s

@pytest.fixture
def service():
    db=DB()
    with db.transaction() as s:
        for key,client,expires in [("a","one",10),("b","two",9),("c","one",11),("d","other",1)]:
            s.add(MachineGrant(digest=key,client_id=client,scopes="read",expires=expires))
    yield MachineCredentials(db,{},None)
    db.engine.dispose()

def test_preview_and_oldest_first_budget(service):
    opts=dict(actor=1,authorize=lambda *a:True,limit=1,now=10)
    assert expired_grant_selection(service,["one","two"],dry_run=True,**opts)=={
        "selected":{"one":0,"two":1},"removed":0,"more":True,"as_of":10}
    assert expired_grant_selection(service,["one","two"],**opts)["removed"]==1
    assert expired_grant_selection(service,["one","two"],**opts)["removed"]==1
    with service.db.transaction() as s:
        assert set(s.scalars(select(MachineGrant.digest)))=={"c","d"}

def test_authorize_all_before_query(service):
    before=service.db.calls
    with pytest.raises(PermissionError):
        expired_grant_selection(service,["one","two"],actor=1,authorize=lambda a,c,o:c=="one")
    assert service.db.calls==before

def test_preview_permission_does_not_allow_prune(service):
    auth=lambda a,c,o:o=="preview"
    expired_grant_selection(service,["one"],actor=1,authorize=auth,dry_run=True)
    with pytest.raises(PermissionError):
        expired_grant_selection(service,["one"],actor=1,authorize=auth)

@pytest.mark.parametrize("clients",[[],["one","one"],[[]],"one"])
def test_invalid_selection(service,clients):
    with pytest.raises(ValueError):
        expired_grant_selection(service,clients,actor=1,authorize=lambda *a:True)
