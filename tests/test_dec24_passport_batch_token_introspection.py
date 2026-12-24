from types import SimpleNamespace
from itertools import repeat
import pytest
from pyweb import Database
from pyweb.security import digest
from pyweb.passport_machine import MachineClient,MachineCredentials,MachineGrant
from pyweb.passport_introspection import introspect_many,revoke_client

@pytest.fixture
def service():
    db=Database("sqlite://")
    MachineGrant.__table__.create(db.engine)
    config=MachineClient(digest("x"*43),frozenset({"read"}))
    svc=MachineCredentials(db,{"one":config,"two":config},SimpleNamespace(allow=lambda key:True))
    yield svc
    db.engine.dispose()

def test_batch_order_duplicates_and_isolation(service):
    a=service.issue("one",["read"])["access_token"]
    b=service.issue("two",["read"])["access_token"]
    rows=introspect_many(service,"one",[b,a,"invalid",a,None],now=0)
    assert [row["active"] for row in rows]==[False,True,False,True,False]
    assert rows[1]==rows[3]
    assert rows[1] is not rows[3]
    assert set(rows[1])=={"active","client_id","scope","exp","token_type"}

def test_revocation_and_expiration(service):
    a=service.issue("one",["read"])["access_token"]
    active=introspect_many(service,"one",[a],now=0)[0]
    assert introspect_many(service,"one",[a],now=active["exp"])==({"active":False},)
    revoke_client(service,"one")
    assert introspect_many(service,"one",[a],now=0)==({"active":False},)

def test_invalid_inventory(service):
    with pytest.raises(ValueError):
        introspect_many(service,"one",repeat("bad"),maximum=3)
    with pytest.raises(ValueError):
        introspect_many(service,"one","bad")
    with pytest.raises(ValueError):
        introspect_many(service,"one",[],now=True)

def test_unknown_client_and_empty(service):
    assert introspect_many(service,"unknown",["bad"])==({"active":False},)
    assert introspect_many(service,"one",[])==()
