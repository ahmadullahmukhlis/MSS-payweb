from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from pyweb.passport_machine import MachineCredentials,MachineClient,MachineGrant
from pyweb.passport_scope_inventory import scope_inventory_batch,scope_inventory_batch_report

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://")
        MachineGrant.__table__.create(self.engine)
        self.calls=0
    @contextmanager
    def transaction(self):
        self.calls+=1
        with Session(self.engine) as s,s.begin():
            yield s

def service():
    db=DB()
    clients={k:MachineClient("a"*64,frozenset({"read","write"})) for k in ("a","b","empty","hidden")}
    result=MachineCredentials(db,clients,None)
    with db.transaction() as s:
        for i,(client,scopes,expires) in enumerate([
            ("a","read write",101),("a","read obsolete",102),("b","write",101),
            ("b","read",100),("hidden","read",200)]):
            s.add(MachineGrant(digest=str(i),client_id=client,scopes=scopes,expires=expires))
    return result

def test_batch_scope_order_and_expiration():
    svc=service()
    before=svc.db.calls
    result=scope_inventory_batch_report(svc,"u",["b","a","empty"],lambda *a:True,now=100)
    assert svc.db.calls==before+1
    assert result["active_tokens"]==3
    assert list(result["clients"])==["b","a","empty"]
    assert result["clients"]["a"]["scopes"]=={"read":2,"write":1}
    assert result["clients"]["empty"]["active_tokens"]==0
    assert result["clients"]["b"]["unused"]==("read",)

def test_global_budget():
    with pytest.raises(ValueError,match="budget"):
        scope_inventory_batch(service(),"u",["a","b"],lambda *a:True,now=100,limit=2)

def test_denial_precedes_database():
    svc=service()
    before=svc.db.calls
    with pytest.raises(PermissionError):
        scope_inventory_batch(svc,"u",["a","b"],lambda a,k:k=="a",now=100)
    assert svc.db.calls==before

@pytest.mark.parametrize("ids",[[],["a","a"],["unknown"],"a",[[]]])
def test_invalid_inventory(ids):
    with pytest.raises(ValueError):
        scope_inventory_batch(service(),"u",ids,lambda *a:True,now=100)

def test_async_authorizer():
    async def authorize(*a):
        return True
    with pytest.raises(TypeError):
        scope_inventory_batch(service(),"u",["a"],authorize,now=100)
