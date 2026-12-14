import pytest
from pyweb import Database
from pyweb.passport_machine import MachineClient,MachineCredentials,MachineGrant
from pyweb.passport_machine_admin import MachineClientAdmin

def test_inventory_and_client_scoped_revocation():
    db=Database("sqlite://")
    MachineGrant.__table__.create(db.engine)
    c=MachineClient("a"*64,frozenset({"read"}))
    service=MachineCredentials(db,{"one":c,"two":c},None)
    admin=MachineClientAdmin(service,lambda actor,client,action:actor==1 and client=="one")
    try:
        service.issue("one",["read"]);service.issue("one",["read"]);service.issue("two",["read"])
        assert admin.inventory(1,"one")["active_tokens"]==2
        with pytest.raises(PermissionError):admin.revoke_all(1,"two")
        assert admin.revoke_all(1,"one")==2
        assert admin.inventory(1,"one")["active_tokens"]==0
        assert MachineClientAdmin(service,lambda *a:True).inventory(1,"two")["active_tokens"]==1
        assert admin.revoke_all(1,"one")==0
    finally:db.engine.dispose()
